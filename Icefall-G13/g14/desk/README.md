# Offline terrain review

1 January 2027 · [Evidence snapshot](../coverage/README.md)

This standalone browser groups the frozen 184 inventory records and 64 additional original checks. It preserves missing entries and separates observations, experiments, proxies and G13 labels. Its map comparison shows complete paired present-day histories at the same extent. No new score or combined history is assigned. The review is fixed at ae89771d706e9be4231d36300c3695731fbfefe3, before several experiments completed. Later reports should be read separately.

Build from Icefall-G13 with both verified G13 and F1 releases. The libraries for the [history film](../fabric/film.py) are needed. To repeat the browser check, provide Playwright with local Chromium via ICE_CHROMIUM. The reader itself has no external dependencies. Only following a source link uses the network.

    python -B g14/desk/build.py /path/to/G13/release runs/g14-fabric/output runs/desk
    ICE_CHROMIUM=/path/to/chromium python -B g14/desk/check.py runs/desk

Open Icefall-Review.html, choose a section, and filter by group and evidence type. Search for a term or an exact entry such as #48 or #R03. Arrow keys move by one filtered entry. The slash key returns to search. The original result, if present, remains visible under the new observation. [Verification](verification.json) includes four sizes, all 248 rows and the number of link instances. The browser checked the rendered titles, local interactions, anchor prefix, layout overflow and absence of external requests. It did not visit 949 links. Source paths and excerpts are checked independently in coverage.
