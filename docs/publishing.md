# Publishing Toodles Compact 32

The public [model on Hugging Face](https://huggingface.co/wellwineo/toodles-compact-32) and [browser demo](https://toodles.playground.uspenskiy.tech/) are separate deployments. A push to GitHub does not update either service.

## Enter the publishing shell

From the repository root, use Nix with `nix-command` and `flakes` enabled. The [flake](../flake.nix) provides Wrangler, Python and the Hugging Face CLI. The Python API and `hf` come from the same package. [flake.lock](../flake.lock) pins the toolchain for Apple Silicon and Linux (ARM64 and x86-64).

```sh
nix develop
hf version
wrangler --version
```

Run the remaining commands inside this shell. Use the same checkout for both uploads so the site can link to the new model. The Mac training environment stays separate. Credentials use the tools' normal local storage and should never go in the flake.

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

## Cloudflare Pages

```sh
python tools/build_site.py
python -m http.server 8795 --directory site --bind 127.0.0.1
```

Open [the local build](http://127.0.0.1:8795/), test both languages and check the external links. The [browser runtime](../browser/README.md) and [speech assets](../voice/README.md) are included in the output. Each asset stays below the [25 MiB Pages limit](https://developers.cloudflare.com/pages/platform/limits/). Do not upload the repository root.

Choose one deployment method when creating the Pages project. [Direct Upload](https://developers.cloudflare.com/pages/get-started/direct-upload/) and [Git integration](https://developers.cloudflare.com/pages/configuration/git-integration/) are separate project types.

* For a dashboard upload, use `dist/toodles-pages.zip`. Its root has `index.html` and `_headers`.
* For Git integration, connect the repository, select `main`, set the build command to `python3 tools/build_site.py` and output directory to `site`. Use Python 3.12. The build downloads and checks the runtime, speech models and licenses.
* The public demo uses a Direct Upload project named `toodles`. To deploy a new build, use the commands below. For your own project, first create a separate Pages project and substitute its name.

```sh
wrangler login
wrangler whoami
wrangler pages deploy site --project-name toodles --branch main
```

Check the production URL returned by Pages. A successful response for the landing page alone does not establish that the speech or model workers loaded. Test a timer, a cancellation, a changed schema and a microphone recording over HTTPS.

## Optional browser check

Install the [Chromium test tools](../browser/README.md#chromium-checks). With the local site running, the following command checks the interface, the content security policy, locale changes, refusal, replay and custom schemas. It blocks requests to other origins.

```sh
NODE_PATH=.local/browser-tests/node_modules node browser/site-smoke.cjs http://127.0.0.1:8795/
```

Pass a second argument pointing to an English WAV saying “light up the lights in the kitchen” with a few seconds of silence to exercise the microphone path with simulated input.
