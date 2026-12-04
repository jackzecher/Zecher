// Variables used by Scriptable.
// icon-color: deep-blue; icon-glyph: water;
// Watershed: an endless landscape where water follows the land.

// PROJECT FOLDER BOOKMARK: change this one setting to your bookmark's name.
const BOOKMARK_NAME = "Watershed";

await openWatershed();
Script.complete();

async function openWatershed() {
  try {
    const files = FileManager.local();
    let root;
    try {
      root = files.bookmarkedPath(BOOKMARK_NAME);
    } catch (error) {
      throw new Error(
        `Folder bookmark "${BOOKMARK_NAME}" is unavailable.\n\n` +
        "In Scriptable > Settings > File Bookmarks, add a bookmark for the extracted Watershed folder (the one containing README.txt and runtime). " +
        "Name it Watershed, or put its name in BOOKMARK_NAME, then run this script again.");
    }
    if (!root || !files.fileExists(root) || !files.isDirectory(root)) {
      throw new Error(`The folder for bookmark "${BOOKMARK_NAME}" is missing or is not a folder.\n\nRecreate the bookmark so it selects the extracted Watershed folder.`);
    }
    const runtime = files.joinPath(files.joinPath(root, "runtime"), "index.html");
    if (!files.fileExists(runtime)) {
      throw new Error("Missing runtime/index.html in the bookmarked folder.\n\nExtract Watershed.zip again and bookmark its Watershed folder.");
    }
    try {
      await files.downloadFileFromiCloud(runtime);
    } catch (error) {
      throw new Error("Could not download runtime/index.html from iCloud. In Files, download the Watershed folder, then run this again.\n\n" + describe(error));
    }
    const html = files.readString(runtime);
    if (typeof html !== "string" || !html.includes("<!-- WATERSHED_OFFLINE_V1 -->")) {
      throw new Error("runtime/index.html is not the Watershed bundle. Extract Watershed.zip again.");
    }
    const view = new WebView();
    await view.loadHTML(html);
    await view.present(true);
  } catch (error) {
    const alert = new Alert();
    alert.title = "Watershed";
    alert.message = describe(error);
    alert.addAction("OK");
    await alert.presentAlert();
  }
}

function describe(error) {
  return error && error.message ? String(error.message) : String(error);
}
