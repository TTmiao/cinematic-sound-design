// Pass this function's source to page.evaluate on an open YouTube transcript.
// No network, player control, file I/O, or hidden application data.
(() => {
  const u = new URL(location.href);
  const id = u.searchParams.get("v");
  if (!/(^|\.)youtube\.com$/.test(u.hostname) || !/^[A-Za-z0-9_-]{11}$/.test(id || "")) throw Error("Open a YouTube watch page");
  const list = document.querySelectorAll("transcript-segment-view-model, ytd-transcript-segment-renderer");
  const rows = [...list].filter(e => e.getClientRects().length).map(e => {
    const stamp = (e.querySelector(".ytwTranscriptSegmentViewModelTimestamp, .segment-timestamp") || e.children[0]).innerText.trim();
    const text = e.querySelector("span[role=text], .segment-text")?.innerText.trim();
    if (!/^(?:\d+:){1,2}\d\d$/.test(stamp) || !text) throw Error("Inspect caption format");
    return {start: stamp.split(":").reduce((a,b)=>a*60+Number(b),0),text};
  });
  if (!rows.length) throw Error("No transcript visible. Check the transcript panel.");
  const chapters = (document.querySelector("#description-inline-expander")?.innerText || "").split("\n").map(l=>l.trim()).filter(l=>/^\d{1,2}:\d\d\s/.test(l));
  return {id, title:document.title, chapters, rows};
})()
