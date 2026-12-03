// Variables used by Scriptable.
// icon-color: deep-green; icon-glyph: leaf;
// Nature Walk 1.0.0: an endless, quiet woodland to wander.

// PROJECT FOLDER BOOKMARK: change this one setting to your bookmark's name.
const BOOKMARK_NAME = "NatureWalk";

await openNatureWalk();
Script.complete();

async function openNatureWalk() {
  try {
    if (typeof BOOKMARK_NAME !== "string" || !BOOKMARK_NAME.trim()) {
      throw new Error("Set BOOKMARK_NAME near the top of this script to the name of your Scriptable folder bookmark.");
    }
    const files = FileManager.local();
    let root;
    try {
      root = files.bookmarkedPath(BOOKMARK_NAME);
    } catch (error) {
      throw new Error(
        `Folder bookmark "${BOOKMARK_NAME}" is unavailable.\n\n` +
        "In Scriptable > Settings > File Bookmarks, add a bookmark for the extracted NatureWalk folder (the one containing README.txt and runtime). " +
        "Use that bookmark's name in BOOKMARK_NAME, then run this script inside Scriptable."
      );
    }
    if (typeof root === "string" && root.split("/").includes(".Trash")) {
      throw new Error(`Folder bookmark "${BOOKMARK_NAME}" points into Recently Deleted.\n\nRecreate the bookmark so it selects the current NatureWalk folder.`);
    }
    if (!root || !files.fileExists(root) || !files.isDirectory(root)) {
      throw new Error(`The folder for bookmark "${BOOKMARK_NAME}" is missing or is not a folder.\n\nOpen the extracted NatureWalk folder in Files, then recreate its bookmark in Scriptable.`);
    }

    const runtime = files.joinPath(files.joinPath(root, "runtime"), "index.html");
    if (!files.fileExists(runtime) || files.isDirectory(runtime)) {
      throw new Error("Missing required file: runtime/index.html\n\n" + `Bookmarked folder: ${root}\n\n` +
        "Select the NatureWalk folder containing README.txt and runtime, or extract NatureWalk.zip again.");
    }
    try {
      await files.downloadFileFromiCloud(runtime);
    } catch (error) {
      throw new Error("Could not download runtime/index.html from iCloud.\n\nIn Files, download the NatureWalk folder and wait for it to finish, then run this script again.\n\n" + describe(error));
    }
    let html;
    try {
      html = files.readString(runtime);
    } catch (error) {
      throw new Error("Could not read runtime/index.html.\n\n" + describe(error));
    }
    if (typeof html !== "string" || !html.includes("<!-- NATURE_WALK_OFFLINE_V1 -->")) {
      throw new Error("runtime/index.html is empty or is not the Nature Walk offline bundle.\n\nExtract NatureWalk.zip again and bookmark its NatureWalk folder.");
    }
    const setupMarker = "/* NATURE_WALK_NATIVE_SETUP */";
    if (!html.includes(setupMarker)) {
      throw new Error("runtime/index.html is missing the Nature Walk setup marker.\n\nExtract the complete NatureWalk ZIP again.");
    }

    // Preferences and the journal are optional: a missing or damaged file
    // must never stop the walk from opening.
    const preferencesPath = files.joinPath(root, "preferences.json");
    const journalPath = files.joinPath(root, "journal.json");
    const preferences = await readJson(files, preferencesPath);
    const journal = await readJson(files, journalPath);
    const setup = "window.__NW_PREFERENCES__=" + safeJson(preferences) + ";window.__NW_JOURNAL__=" + safeJson(journal) + ";window.__NW_NATIVE_BRIDGE__=true;";
    html = html.replace(setupMarker, () => setup);

    const view = new WebView();
    // Two fixed commands save small JSON documents into the bookmarked folder.
    // They never take a file path from the page.
    const commands = {
      preferences: {path: preferencesPath, limit: 4096},
      journal: {path: journalPath, limit: 32768},
    };
    view.shouldAllowRequest = request => {
      const url = request && typeof request.url === "string" ? request.url : "";
      if (!/^\s*naturewalk:/i.test(url)) return true;
      const match = /^naturewalk:\/\/(preferences|journal)\?data=([^&#]*)$/.exec(url);
      if (!match) return false;
      const command = commands[match[1]];
      if (url.length > command.limit * 3 + 64) return false;
      let value;
      try {
        const text = decodeURIComponent(match[2]);
        if (text.length > command.limit) return false;
        value = JSON.parse(text);
        if (!value || typeof value !== "object" || Array.isArray(value)) return false;
      } catch (error) { return false; }
      try {
        files.writeString(command.path, JSON.stringify(value));
        report(view, match[1], null);
      } catch (error) {
        report(view, match[1], "Could not save: " + describe(error));
      }
      return false;
    };
    try {
      await view.loadHTML(html);
      await view.present(true);
    } catch (error) {
      throw new Error("Scriptable could not open the Nature Walk view.\n\nReopen Scriptable and run NatureWalk again.\n\n" + describe(error));
    }
  } catch (error) {
    const alert = new Alert();
    alert.title = "Nature Walk";
    alert.message = describe(error);
    alert.addAction("OK");
    await alert.presentAlert();
  }
}

// The page validates every field again; this only guarantees plain JSON.
async function readJson(files, path) {
  try {
    if (!files.fileExists(path) || files.isDirectory(path)) return null;
    await files.downloadFileFromiCloud(path);
    const text = files.readString(path);
    if (typeof text !== "string" || text.length > 40000) return null;
    const value = JSON.parse(text);
    return value && typeof value === "object" && !Array.isArray(value) ? value : null;
  } catch (error) { return null; }
}

function safeJson(value) {
  // Escape characters that could close the script element or break a line.
  return JSON.stringify(value === undefined ? null : value).replace(/</g, "\\u003c").replace(/\u2028/g, "\\u2028").replace(/\u2029/g, "\\u2029");
}

async function report(view, kind, error) {
  try {
    await view.evaluateJavaScript("window.__nwSaved && window.__nwSaved(" + JSON.stringify(kind) + "," + JSON.stringify(error) + ")");
  } catch (closed) { /* the view may already be closed */ }
}

function describe(error) {
  return error && error.message ? String(error.message) : String(error);
}
