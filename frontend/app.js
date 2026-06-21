const API_BASE_URL = "http://127.0.0.1:8000";

document.addEventListener("DOMContentLoaded", () => {
    initPlayground();
    setupGlobalEventListeners();
    fetchSchema();
    fetchHistory();

    // Force a structural fallback loop to poll changes if event cycles get swallowed by browser context
    setInterval(() => {
        fetchSchema();
        fetchHistory();
    }, 3000);
});

function setupGlobalEventListeners() {
    const inspectBtn = document.getElementById("btn-inspect-db");
    if (inspectBtn) {
        inspectBtn.addEventListener("click", () => {
            fetchSchema();
            fetchHistory();
        });
    }

    const commitForm = document.getElementById("vcs-commit-action-form");
    if (commitForm) {
        commitForm.addEventListener("submit", handleCommitSubmit);
    }
}

async function fetchSchema() {
    const schemaViewer = document.getElementById("live-db-structure-container");
    if (!schemaViewer) return;

    try {
        const response = await fetch(`${API_BASE_URL}/inspect?t=${Date.now()}`, {
            cache: "no-store"
        });
        if (!response.ok) throw new Error("Failed to extract active database schema.");

        const data = await response.json();
        renderSchema(data.schema || {});
    } catch (error) {
        schemaViewer.innerHTML = `<p class='error-notice'>Error loading schema: ${error.message}</p>`;
    }
}

function renderSchema(schema) {
    const schemaViewer = document.getElementById("live-db-structure-container");
    if (!schemaViewer) return;

    if (Object.keys(schema).length === 0) {
        schemaViewer.innerHTML = "<p class='empty-notice'>The target database is currently empty.</p>";
        return;
    }

    let html = "";
    for (const [tableName, tableData] of Object.entries(schema)) {
        html += `
            <div class="table-card-wrapper">
                <div class="table-header-title">${tableName}</div>
                <div class="table-columns-body">
        `;

        const columnsObj = tableData.columns || {};
        for (const [columnName, colDetails] of Object.entries(columnsObj)) {
            let badges = "";
            if (colDetails.pk) badges += ` <span class="pk-badge">PK</span>`;
            if (colDetails.notnull) badges += ` <span class="nn-badge">NN</span>`;

            html += `
                <div class="column-data-row">
                    <span class="column-name"><strong>${columnName}</strong></span>
                    <span class="column-type">[${colDetails.type}]</span>
                    ${badges}
                </div>
            `;
        }

        html += `
                </div>
            </div>
        `;
    }
    schemaViewer.innerHTML = html;
}

async function fetchHistory() {
    const historyTimeline = document.getElementById("commit-history-tree-container");
    if (!historyTimeline) return;

    try {
        const response = await fetch(`${API_BASE_URL}/history?t=${Date.now()}`, {
            cache: "no-store"
        });
        if (!response.ok) throw new Error("Failed to load version history logs.");

        const data = await response.json();
        renderHistory(data.history || []);
    } catch (error) {
        historyTimeline.innerHTML = `<p class='error-notice'>Error loading history: ${error.message}</p>`;
    }
}

function renderHistory(history) {
    const historyTimeline = document.getElementById("commit-history-tree-container");
    if (!historyTimeline) return;

    if (history.length === 0) {
        historyTimeline.innerHTML = "<p class='empty-notice'>No version snapshots recorded yet.</p>";
        return;
    }

    let html = "";
    history.forEach(commit => {
        html += `
            <div class="commit-history-item" data-id="${commit.id}">
                <div class="commit-meta-row">
                    <span class="commit-id-tag">#${commit.id.substring(0, 7)}</span>
                    <span class="commit-time-stamp">${commit.timestamp}</span>
                </div>
                <p class="commit-message-text">${commit.message}</p>
            </div>
        `;
    });
    historyTimeline.innerHTML = html;
}

function initPlayground() {
    const addColBtn = document.getElementById("btn-playground-add-column");
    const container = document.getElementById("playground-columns-input-list-container");
    const playForm = document.getElementById("playground-table-factory-form");

    if (addColBtn && container) {
        addColBtn.addEventListener("click", () => {
            const row = document.createElement("div");
            row.className = "playground-column-entry-row";
            row.innerHTML = `
                <input type="text" placeholder="column_name" class="col-name" required />
                <select class="col-type">
                    <option value="TEXT">TEXT</option>
                    <option value="INTEGER">INTEGER</option>
                    <option value="REAL">REAL</option>
                    <option value="BLOB">BLOB</option>
                </select>
                <label><input type="checkbox" class="col-pk" /> PK</label>
                <label><input type="checkbox" class="col-notnull" /> NN</label>
                <button type="button" onclick="this.parentElement.remove()" class="btn-remove-row" style="color: var(--accent-red); background:none; border:none; cursor:pointer;">×</button>
            `;
            container.appendChild(row);
        });
    }

    if (playForm) {
        playForm.addEventListener("submit", handlePlaygroundSubmit);
    }
}

async function handlePlaygroundSubmit(e) {
    e.preventDefault();

    const tableNameInput = document.getElementById("input-playground-table-name");
    if (!tableNameInput) return;

    const tableName = tableNameInput.value.trim();
    const rows = document.querySelectorAll("#playground-columns-input-list-container .playground-column-entry-row");

    const columns = [];
    rows.forEach(row => {
        columns.push({
            name: row.querySelector(".col-name").value,
            type: row.querySelector(".col-type").value,
            pk: row.querySelector(".col-pk").checked,
            notnull: row.querySelector(".col-notnull").checked
        });
    });

    try {
        const response = await fetch(`${API_BASE_URL}/create-table`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ table_name: tableName, columns: columns })
        });

        if (!response.ok) {
            const errData = await response.json();
            throw new Error(errData.detail || "Failed to create table.");
        }

        tableNameInput.value = "";
        document.getElementById("playground-columns-input-list-container").innerHTML = "";

        await fetchSchema();
    } catch (error) {
        alert(`Error modifying schema: ${error.message}`);
    }
}

async function handleCommitSubmit(e) {
    e.preventDefault();
    const msgInput = document.getElementById("commit-message-input-field");
    if (!msgInput) return;

    try {
        const response = await fetch(`${API_BASE_URL}/commit`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ message: msgInput.value.trim() })
        });

        if (!response.ok) throw new Error("Failed to create schema commit.");

        msgInput.value = "";

        await fetchHistory();
        await fetchSchema();
    } catch (error) {
        alert(`Commit Error: ${error.message}`);
    }
}