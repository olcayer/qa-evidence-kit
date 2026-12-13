# Release checklist

1. Review changes against the previous tag and confirm that the working tree is clean. Verify MIT licensing, synthetic fixtures and the absence of private artifacts.
2. Check that the package version, project metadata, README, changelog and generated HTML agree.
3. Run the full tests, regenerate examples using the README commands and compare with the versions under examples. Verify both the old single-report output and a regression gate exit code of 1.
4. Install from a clean build. Test the command outside the checkout. Build the Docker image and verify network-disabled, non-root execution.
5. Record the exact checks and outstanding gaps in verification.md. Review the supported platforms, known limitations and security policy.
6. After explicit maintainer authorization, submit the branch for review and check the hosted CI matrix. Resolve failures before release.
7. Only with release authorization, merge the reviewed changes, tag the approved commit and publish the release notes. Check the published files against the approved commit. Package publication is a separate decision.
