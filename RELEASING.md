# Releasing

This project follows [Semantic Versioning](https://semver.org/) and [Keep a
Changelog](https://keepachangelog.com/en/1.1.0/). Package versions come from
Git tags through `setuptools-scm`; do not edit a version file.

## Release Checklist

- [ ] Run `make verify` (checks, tests, build, docs and doc examples; works offline).
- [ ] Run `make linkcheck` (documentation links; it needs the network, so it is not
      part of `make verify`).
- [ ] Run `make basemap-names` and commit the list if it changed (`chart.check()`
      reads it; it needs the network but no token).
- [ ] Run `make live-smoke` once (the target adds `--yes` itself) with a real token before releasing (it makes one
      throwaway chart, updates, publishes and deletes it; it uses API credits, so it is
      not part of `make verify`).
- [ ] See how well AI agents use the release candidate. Run `make agent-test-prepare
      FOLDER=/tmp/agents AGENT_ARGS="--testpypi VERSION"`, have a new agent answer each
      request as the README in that folder says, and run `make agent-test-grade
      FOLDER=/tmp/agents`. No token or credits are needed. A wrong answer is a reason to
      read the script and ask whether our descriptions or errors misled the agent. It
      does not have to stop the release.
- [ ] Review `CHANGELOG.md` and move relevant `Unreleased` entries into a
      dated version section.
- [ ] Choose a major, minor, or patch version according to Semantic Versioning.
- [ ] The maintainer names the version to release (an agent never picks it).
- [ ] Merge the release PR.
- [ ] Create or confirm the exact version tag on the release PR's merge commit
      to trigger package publication.
- [ ] Confirm the release workflow published the expected package to PyPI.
- [ ] Complete the post-merge GitHub Release follow-up below.
- [ ] Confirm Read the Docs built the matching documentation.

## Post-merge GitHub Release Follow-up

Do not create the GitHub Release until the release PR has merged, the exact
version tag exists, and the package publication has completed. The tag must
point to the expected merge commit.

1. Record the release PR's merge commit and confirm the exact tag resolves to
   it:

   ```sh
   VERSION=2.0.1
   EXPECTED_COMMIT=<release-pr-merge-commit>
   git fetch origin --tags
   test "$(git rev-parse "${VERSION}^{commit}")" = "$EXPECTED_COMMIT"
   ```

2. Prepare concise release notes from the matching version section in
   `CHANGELOG.md`. After the package publication succeeds, create the
   GitHub Release from the existing tag:

   ```sh
   gh release create "$VERSION" \
     --verify-tag \
     --title "$VERSION" \
     --notes-file /path/to/release-notes.md
   ```

   The GitHub UI may be used instead, but select the existing tag and publish
   the release rather than creating a draft or prerelease.

3. Verify that the public release uses the expected tag and commit:

   ```sh
   test "$(gh release view "$VERSION" --json tagName --jq .tagName)" = "$VERSION"
   test "$(gh release view "$VERSION" --json isDraft,isPrerelease \
     --jq '(.isDraft == false and .isPrerelease == false)')" = "true"
   test "$(git rev-parse "${VERSION}^{commit}")" = "$EXPECTED_COMMIT"
   ```

## Documentation Deployment

Package documentation lives in this repository under `docs/` and is published
by [Read the Docs](https://readthedocs.org/) from `.readthedocs.yaml`. Read the
Docs rebuilds automatically on pushes to `main` and on tags; no separate
GitHub Actions deploy step is involved. The `.github/workflows/docs.yml`
workflow only builds the Sphinx site (`make docs-check`) and checks links
(`make linkcheck`) as CI validation.

## PyPI Publication

Releases publish to PyPI from the `release` job in
`.github/workflows/continuous-deployment.yml`, authenticating with the
`PYPI_API_TOKEN` repository secret.

## Release Candidates

Release candidates go to [TestPyPI](https://test.pypi.org/project/datawrapper/),
not production PyPI. Tags containing `rc` (for example `2.1.0rc1`) are skipped by
the production `release` job.

1. Once the maintainer has named the version, tag the commit you want to test, for
   example `2.1.0rc1`, and push the tag. CI runs the checks and tests; nothing is
   published.
2. Open the Actions tab (or dispatch the workflow with `gh api`), run "Continuous
   deployment" on that tag, and choose the `testpypi` target. The
   `release-candidate` job uploads through the `testpypi` environment.
3. Try it out from TestPyPI, resolving dependencies from PyPI:

   ```sh
   uv venv /tmp/datawrapper-rc
   uv pip install --python /tmp/datawrapper-rc/bin/python \
     --index-url https://test.pypi.org/simple/ \
     --extra-index-url https://pypi.org/simple/ \
     --index-strategy unsafe-best-match \
     --prerelease allow datawrapper==2.1.0rc1
   ```

4. If it needs fixes, merge them and tag the next candidate (`2.1.0rc2`).
   TestPyPI never accepts the same version twice.

One-time setup (repository owner): on test.pypi.org add a trusted publisher for
`datawrapper` (workflow `continuous-deployment.yml`, environment `testpypi`), and
create a `testpypi` environment in the repository settings, ideally with
required reviewers.

## Agent Boundaries

The maintainer has given agents permission to run the release, with these limits:

- **The maintainer names the version.** An agent never picks a version number. It
  proceeds with a tag only after the maintainer has written the exact version in
  the conversation or on the tracking issue.
- **Release candidates.** An agent may tag `X.Y.ZrcN`, push the tag, run the
  TestPyPI workflow and install the candidate in a fresh environment to try it.
- **Final release.** An agent may tag the final version, publish it and create the
  GitHub Release only after a release candidate of that version installed from
  TestPyPI without problems and the maintainer has named the version to release.
  Check the tag resolves to the release PR's merge commit first.
- **Merging.** An agent may merge a pull request when CI is green, there is no
  merge conflict and every review thread is resolved. Use the squash merge, and
  merge a stack from the top, waiting for CI after each.
- **Never.** Change repository settings, secrets or environments, force-push, move
  or delete a published tag, or yank a release. If a step fails, stop and ask the
  maintainer.
