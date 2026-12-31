# Publishing Toodles Compact 32

The [browser demo](https://toodles.playground.uspenskiy.tech/) runs on Cloudflare Pages. The [model on Hugging Face](https://huggingface.co/wellwineo/toodles-compact-32) has a separate manual release process.

## Automatic demo releases

Cloudflare Pages and GitHub Actions run independently. Pushing to `main` starts the Pages production build. A green Actions run only establishes that the test suite passed. Check the commit and deployment status in Pages before reporting a release.

The [Browser demo workflow](../.github/workflows/pages.yml) runs for changes to site inputs on pull requests and on `main`. It builds `dist/toodles-pages.zip`, unpacks it and opens the result in Chromium. Tests cover English and Russian, schema editing, cancellation, replay, the decision trace and microphone readiness. Runs on `main` retain the tested ZIP for seven days for comparison. The workflow has read-only repository access. It receives no Cloudflare credentials.

### Cloudflare Pages settings

Use [Git integration](https://developers.cloudflare.com/pages/get-started/git-integration/) with the Cloudflare Workers & Pages GitHub App. For a new installation choose **Only select repositories** and grant access to `wellWINeo/toodles` only. No Cloudflare API token belongs in GitHub Actions.

| Setting | Value |
|---|---|
| Project | `toodles-git` |
| GitHub repository | `wellWINeo/toodles` |
| Production branch | `main`, automatic production deployments enabled |
| Preview branches | Disabled |
| Root directory | Repository root |
| Build command | `python3 tools/build_site.py` |
| Output directory | `site` |
| Build environment | `PYTHON_VERSION=3.12`, `SKIP_DEPENDENCY_INSTALL=1` |

The static build uses the Python standard library. [Skip automatic dependency installation](https://developers.cloudflare.com/pages/configuration/build-image/#skip-dependency-install) so the Linux builder leaves the Mac training dependencies in `requirements.txt` alone. The build downloads and verifies the browser runtime and both voice models.

Match the `Source commit` lines in the Pages and Actions logs, then compare `Static site SHA-256`. The digest covers each relative path and its file contents in sorted order. The ZIP itself can differ because of file timestamps.

## Enter the publishing shell

From the repository root, use Nix with `nix-command` and `flakes` enabled. The [flake](../flake.nix) provides Wrangler, Python and the Hugging Face CLI. The Python API and `hf` come from the same package. [flake.lock](../flake.lock) pins the toolchain for Apple Silicon and Linux (ARM64 and x86-64).

```sh
nix develop
hf version
wrangler --version
```

Run the remaining commands inside this shell. Commit the model link in the same checkout that builds the site. The Mac training environment stays separate. Credentials use the tools' normal local storage and should never go in the flake.

For a one-off command without entering an interactive shell, use `nix develop --command python hub/publish.py`. This builds the archive locally.

## Hugging Face

[hub/publish.py](../hub/publish.py) verifies the canonical ZIP, each of the 14 model files and their SHA-256 digests. The default command writes `dist/toodles-hub.zip` locally. Its root contains the [model card](../hub/README.md), `compact32.zip`, `results/models/`, notices and checksums. For a dashboard upload, extract the outer ZIP and upload the contents, keeping the inner model ZIP intact.

```sh
python hub/publish.py
```

To [publish using the Hub API](https://huggingface.co/docs/huggingface_hub/guides/upload), sign in with a token that permits creating and writing repositories. Enter it only at the CLI prompt. The command creates a new public model under the authenticated personal account. It stops if the repository already exists.

```sh
hf auth login
hf auth whoami
python hub/publish.py --publish
```

Check the printed model URL. The script records the successful ID in `dist/hub-id.txt`. A subsequent site build updates the link in `site/index.html`. Commit that change to preserve the direct link in clean builds. When publishing a fork, also update the demo and source URLs in the card before uploading it.

## Local build and production checks

```sh
python tools/build_site.py
python -m http.server 8795 --directory site --bind 127.0.0.1
```

Open [the local build](http://127.0.0.1:8795/), test both languages and check the external links. The [browser runtime](../browser/README.md) and [speech assets](../voice/README.md) are included in the output. Each asset stays below the [25 MiB Pages limit](https://developers.cloudflare.com/pages/platform/limits/). Do not upload the repository root.

Verify the deployed commit on the project’s Pages URL first, then on the custom domain. Check the timer, a cancellation, a changed schema and a microphone recording over HTTPS. The landing page can load even when the speech or model workers fail.

The old `toodles` Direct Upload project is separate from the Git source. Keep its known-good deployment available for rollback during migration. The custom hostname has to be associated with the production project in Pages and its CNAME has to point to that project’s Pages hostname. The DNS record is managed separately through DNSControl.

## Optional browser check

Install the [Chromium test tools](../browser/README.md#chromium-checks). With the local site running, the following command checks the interface, the content security policy, locale changes, refusal, replay and custom schemas. It blocks requests to other origins.

```sh
NODE_PATH=.local/browser-tests/node_modules node browser/site-smoke.cjs http://127.0.0.1:8795/
```

The test simulates microphone permission and startup. To also check speech recognition, pass an English WAV saying “light up the lights in the kitchen” as the second argument. Add a Russian WAV saying “поставь таймер на десять минут” as the third. Leave a few seconds of silence after each command.
