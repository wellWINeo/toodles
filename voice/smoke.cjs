// Use only the supplied WAV and local assets. No physical microphone is opened.
const http = require("node:http");
const fs = require("node:fs/promises");
const { chromium } = require("playwright-core");
const assert = require("node:assert/strict");
const path = require("node:path");

async function smoke(lang, wav) {
  assert.ok(["en", "ru"].includes(lang) && wav, "Usage: node voice/smoke.cjs en|ru input.wav");
  const browser = await chromium.launch({args: [
    "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream",
    "--use-file-for-fake-audio-capture=" + path.resolve(wav),
  ]});
  const requests = [];
  const server = http.createServer(async (req, res) => {
    res.setHeader("Content-Security-Policy", "default-src 'self'; connect-src 'self' blob:; script-src 'self' 'wasm-unsafe-eval'");
    if (req.url === "/") {
      res.setHeader("Content-Type", "text/html");
      return res.end("<!doctype html><title>Voice</title>");
    }
    if (req.method !== "GET" || !/^\/voice\/[\w.-]+$/.test(req.url)) return res.writeHead(404).end();
    requests.push(req.url);
    res.setHeader("Content-Type", req.url.endsWith(".js") ? "text/javascript" : "application/octet-stream");
    try {
      res.end(await fs.readFile(path.join(__dirname, "..", "site", req.url)));
    } catch { res.writeHead(404).end(); }
  });
  try {
    await new Promise(resolve => server.listen(0, "127.0.0.1", resolve));
    const page = await browser.newPage();
    const origin = "http://127.0.0.1:" + server.address().port;
    await page.context().route("**/*", route => {
      if (new URL(route.request().url()).origin === origin) return route.continue();
      return route.abort();
    });
    page.on("console", msg => {
      if (!msg.text().includes("/vosk/blob")) console.log(msg.text());
    });
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.goto(origin);
    const events = await page.evaluate(async lang => {
      const {createSpeech} = await import("./voice/voice.js");
      const speech = await createSpeech(lang);
      const events = [];
      const record = stopAfter => new Promise((resolve, reject) => {
        const deadline = setTimeout(() => reject(new Error("No endpoint")), 12000);
        const row = [];
        events.push(row);
        speech.start((text, final) => {
          row.push({text, final});
          console.log(JSON.stringify({text, final}));
          if (final) {
            clearTimeout(deadline);
            resolve();
          }
        }, reject).then(() => {
          if (stopAfter) setTimeout(() => speech.stop(), stopAfter);
        }, reject);
      });
      await record();
      await record(100);
      await speech.start(() => events.push("unexpected"), error => { throw error; });
      speech.abort();
      await new Promise(resolve => setTimeout(resolve, 300));
      speech.dispose();
      return events;
    }, lang);
    assert.deepEqual(errors, []);
    assert.equal(events.length, 2);
    assert.ok(events[0].some(event => !event.final && event.text));
    assert.ok(events[0].at(-1).text);
    for (const row of events) assert.equal(row.filter(event => event.final).length, 1);
    const models = requests.filter(url => url.endsWith(".bin"));
    assert.ok(models.length > 0 && models.every(url => url.startsWith("/voice/" + lang + "-")));
    console.log("Passed", lang, "interim, endpoint, manual stop, reuse and abort");
  } finally {
    server.close();
    await browser.close();
  }
}

smoke(...process.argv.slice(2)).catch(error => {
  console.error(error);
  process.exitCode = 1;
});
