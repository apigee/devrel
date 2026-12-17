# Pipelines

Each project should have a `pipeline.sh` script that will be run nightly to
install and test your code and alert if there are regression failures.

## pipeline.sh

The `pipeline.sh` script:

- is run whenever a Pull Request changes that project
- is run for all projects each night
- is run on a private continuous integration server after an initial code
  review
- depends on external configuration parameters in the form of environment
  variables to let the pipeline target Apigee X and Edge organizations
- runs in a Docker container defined in the [pipeline-runner Dockerfile](./tools/pipeline-runner/Dockerfile)

  You can run a pipeline locally:

  ```sh
  docker run \
    -v $(pwd):/home \
    -e APIGEE_USER -e APIGEE_PASS -e APIGEE_ORG -e APIGEE_ENV \
    -e APIGEE_X_ORG -e APIGEE_X_ENV -e APIGEE_X_HOSTNAME \
    -v ~/.config:/root/.config \
    -v /var/run/docker.sock:/var/run/docker.sock \
    -it ghcr.io/apigee/devrel-pipeline-runner:latest run-pipelines.sh references/js-callout
  ```

  Where:
  - The `APIGEE_` variables point to your Apigee instance
  - This repo is mounted in the home directory
  - (Required for X) mount your gcloud config folder
  - (Required for Docker-in-Docker pipelines) mount the docker socket
  - Specify a reference e.g. `references/js-callout` or omit to run everything

  Local `docker run` invocations never trigger full-org cleanup (`sackmesser clean all`), default to serial execution (`PIPELINE_CONCURRENCY=1`), and write per-line timestamped logs for each project to `.pipeline-logs/` (with `pipeline-result.json` and `pipeline-result.txt` written at completion). To run multiple sub-projects concurrently or override the per-project timeout locally, pass `-e PIPELINE_CONCURRENCY=2` and/or `-e PROJECT_TIMEOUT=1800` to `docker run`.

  Should you need to make changes to the pipeline runner, you can
  build your own image by running the following command and replacing
  the image reference above:

  ```sh
  docker build -t devrel-pipeline-runner:local ./tools/pipeline-runner
  ```

A simple example of a pipeline can be found in [`references/js-callout/pipeline.sh`](./references/js-callout/pipeline.sh)

### Environment Variables

Currently, pipelines tests can run against Apigee Edge or Apigee X. The
 following environment variables are available for this:

| Variable               | Description                                                                                         |
| ---------------------- | --------------------------------------------------------------------------------------------------- |
| `APIGEE_ORG`           | The name of the Apigee Edge organization                                                            |
| `APIGEE_ENV`           | The name of the Apigee Edge environment                                                             |
| `APIGEE_USER`          | The username of an admin user in this Apigee Edge org                                               |
| `APIGEE_PASS`          | The password of the user above                                                                      |
| `APIGEE_X_ORG`         | The name of the Apigee X organization                                                               |
| `APIGEE_X_ENV`         | The name of the Apigee X environment                                                                |
| `APIGEE_X_HOSTNAME`    | The hostname of the corresponding Apigee X env group                                                |
| `PIPELINE_CONCURRENCY` | Optional. Number of parallel sub-project workers in Wave 2 (default: `1` for serial execution)      |
| `PROJECT_TIMEOUT`      | Optional. Per-project timeout in seconds for synchronous pipelines (default: `1800`; async: `3600`) |

The pipeline context also has the `gcloud` context of a serviceaccount user
 that is an Apigee Administrator for the `APIGEE_X_ORG` Apigee organization.

### Parallel-Safety Contract for `pipeline.sh`

In CI, sub-projects are executed by [orchestrator.py](./tools/pipeline-runner/orchestrator.py) in bounded parallel waves against shared Apigee X and Apigee Edge organizations. By default, any newly added sub-project runs in the Wave 2 parallel pool alongside other sub-projects. Every new or updated `pipeline.sh` must follow these rules:

- **Use unique resource naming:** Prefix or namespace all Apigee proxies, shared flows, API products, developers, apps, KVMs, caches, target servers, keystores, and references with your sub-project's identifier so concurrent runs do not overwrite or delete another project's resources.
- **No org-wide cleanups:** Never run `sackmesser clean all` or delete resources your `pipeline.sh` did not create. Clean up only the resources deployed by your own script.
- **No global SDK or tool mutations:** Do not run `gcloud components install`, write tools into `$HOME` or `/google-cloud-sdk`, or write temporary files to the repository root. Use `mktemp -d` with an `EXIT` trap for temporary working directories (`TMPDIR` and `CLOUDSDK_CONFIG` are isolated per worker by the orchestrator). If your pipeline needs a new CLI or SDK component, add it to [Dockerfile](./tools/pipeline-runner/Dockerfile).
- **Classify exceptions in [concurrency.json](./tools/pipeline-runner/concurrency.json):** If a sub-project cannot avoid sharing mutable org-wide state:
  - Add it to `serial_groups` (under an existing group such as `common-sf`, `oidc-janedoe`, or `cloudrun-sa`, or a new named group) so at most one project in that group runs at a time while unrelated projects continue in parallel.
  - Add it to `exclusive_projects` only if it performs full-org operations or cannot safely overlap with *any* other project (runs alone in Wave 1 after org cleanup, e.g., `tools/apigee-sackmesser`).
  - Dedicated-GCP-project provisioning pipelines that run asynchronously from `t=0` belong in `async_projects` (Wave 0).

## Static Checks

Static code checks via [pre-commit](https://pre-commit.com/)
 are part of the linter workflow. They do not need to be included in your
 pipeline script. We recommend you allow the DevRel [workflows](.github/workflows)
 to automatically run on your fork as this is simpler than running locally. In case
 the workflows are disabled, you can manually enable them again as described in
 [Disabling and enabling a workflow](https://docs.github.com/en/actions/managing-workflow-runs/disabling-and-enabling-a-workflow).
 We don't mind if the Pull Request fails at first due to these checks!

## GitHub Pages

If you would like to generate static HTML as part of your project, you can
create a `generate-docs.sh` script. This script should generate static HTML in
 the subdirectory `./generated/docs`, which is deployed to GitHub
 pages. You can see an example using CodeLabs in [`generate-docs.sh`](./labs/best-practices-hackathon/generate-docs.sh).
