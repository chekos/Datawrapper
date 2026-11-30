"""Comprehensive tests for exception handling without requiring live API access."""

from unittest.mock import Mock

from datawrapper.exceptions import (
    FailedRequestError,
    InvalidRequestError,
    RateLimitError,
)


class TestFailedRequestError:
    """Tests for FailedRequestError exception."""

    def test_failed_request_error_message(self):
        """Test that FailedRequestError formats message correctly."""
        # Create a mock response
        mock_response = Mock()
        mock_response.status_code = 404
        mock_response.content = b"Not Found"

        # Create the exception
        error = FailedRequestError(mock_response)

        # Verify the message
        expected_msg = (
            "Request failed with status code 404. Response content: b'Not Found'"
        )
        assert str(error) == expected_msg

    def test_failed_request_error_with_json_content(self):
        """Test FailedRequestError with JSON error response."""
        mock_response = Mock()
        mock_response.status_code = 400
        mock_response.content = b'{"error": "Invalid request"}'

        error = FailedRequestError(mock_response)

        assert "400" in str(error)
        assert "Invalid request" in str(error)


class TestInvalidRequestError:
    """Tests for InvalidRequestError exception."""

    def test_invalid_request_error_message(self):
        """Test that InvalidRequestError stores custom message."""
        message = "No updates submitted."
        error = InvalidRequestError(message)

        assert str(error) == message

    def test_invalid_request_error_custom_message(self):
        """Test InvalidRequestError with different custom messages."""
        messages = [
            "Missing required parameter",
            "Invalid chart type",
            "No data provided",
        ]

        for msg in messages:
            error = InvalidRequestError(msg)
            assert str(error) == msg


class TestRateLimitError:
    """Tests for RateLimitError exception."""

    def test_rate_limit_error_basic(self):
        """Test basic RateLimitError without resource type."""
        mock_response = Mock()
        mock_response.status_code = 429
        mock_response.content = b'{"message": "Too many requests"}'

        error = RateLimitError(mock_response)

        assert error.status_code == 429
        assert error.response == mock_response
        assert error.resource_type is None
        assert "Rate limit exceeded" in str(error)
        assert "Too many requests" in str(error)

    def test_rate_limit_error_with_resource_type(self):
        """Test RateLimitError with resource type specified."""
        mock_response = Mock()
        mock_response.status_code = 429
        mock_response.content = b'{"message": "Workspace limit reached"}'

        error = RateLimitError(mock_response, resource_type="workspaces")

        assert error.resource_type == "workspaces"
        assert "Rate limit exceeded for workspaces" in str(error)
        assert "Workspace limit reached" in str(error)

    def test_rate_limit_error_invalid_json(self):
        """Test RateLimitError with invalid JSON response."""
        mock_response = Mock()
        mock_response.status_code = 429
        mock_response.content = b"Not JSON content"

        error = RateLimitError(mock_response)

        assert "Rate limit exceeded" in str(error)
        assert error.error_message == "Rate limit exceeded"

    def test_rate_limit_error_no_message_in_json(self):
        """Test RateLimitError when JSON doesn't contain message field."""
        mock_response = Mock()
        mock_response.status_code = 429
        mock_response.content = b'{"error": "rate_limit"}'

        error = RateLimitError(mock_response)

        assert error.error_message == "Rate limit exceeded"

    def test_rate_limit_error_inherits_from_failed_request(self):
        """Test that RateLimitError is a subclass of FailedRequestError."""
        mock_response = Mock()
        mock_response.status_code = 429
        mock_response.content = b"{}"

        error = RateLimitError(mock_response)

        assert isinstance(error, FailedRequestError)
        assert isinstance(error, Exception)


class TestExceptionAttributeAccess:
    """Tests for accessing exception attributes."""

    def test_rate_limit_error_attributes_accessible(self):
        """Test that RateLimitError attributes can be accessed."""
        mock_response = Mock()
        mock_response.status_code = 429
        mock_response.content = b'{"message": "Custom rate limit message"}'

        error = RateLimitError(mock_response, resource_type="charts")

        # Test all attributes are accessible
        assert error.status_code == 429
        assert error.response == mock_response
        assert error.resource_type == "charts"
        assert error.error_message == "Custom rate limit message"

    def test_failed_request_error_with_various_status_codes(self):
        """Test FailedRequestError with various HTTP status codes."""
        status_codes = [400, 401, 403, 404, 500, 502, 503]

        for code in status_codes:
            mock_response = Mock()
            mock_response.status_code = code
            mock_response.content = f"Error {code}".encode()

            error = FailedRequestError(mock_response)

            assert str(code) in str(error)
            assert f"Error {code}" in str(error)


class TestMultipleExceptionTypes:
    """Tests for handling multiple exception types in sequence."""

    def test_different_exceptions_have_different_types(self):
        """Test that different exception types are distinct."""
        mock_response = Mock()
        mock_response.status_code = 429
        mock_response.content = b"{}"

        rate_limit_error = RateLimitError(mock_response)
        failed_request_error = FailedRequestError(mock_response)
        invalid_request_error = InvalidRequestError("Test message")

        # RateLimitError is a FailedRequestError
        assert isinstance(rate_limit_error, RateLimitError)
        assert isinstance(rate_limit_error, FailedRequestError)

        # But FailedRequestError is not a RateLimitError
        assert isinstance(failed_request_error, FailedRequestError)
        assert not isinstance(failed_request_error, RateLimitError)

        # InvalidRequestError is separate
        assert isinstance(invalid_request_error, InvalidRequestError)
        assert not isinstance(invalid_request_error, FailedRequestError)
        assert not isinstance(invalid_request_error, RateLimitError)
