const API_URL = "http://127.0.0.1:8000"; // your FastAPI backend

// generic API caller
async function api(path, method = "GET", body = null) {
    const opts = {
        method,
        headers: {
            "Content-Type": "application/json",
        }
    };
    if (body) opts.body = JSON.stringify(body);

    try {
        const res = await fetch(API_URL + path, opts);
        if (!res.ok) {
            const err = await res.json();
            return { error: err.detail || "Unknown error" };
        }
        return await res.json();
    } catch (err) {
        console.error(err);
        return { error: "Network error" };
    }
}
