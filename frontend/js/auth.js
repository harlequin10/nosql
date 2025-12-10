// auth.js

// helper function to call API
async function api(url, method = "GET", data = null) {
    const options = {
        method,
        headers: { "Content-Type": "application/json" }
    };
    if (data) options.body = JSON.stringify(data);

    const response = await fetch("http://127.0.0.1:8000" + url, options);

    if (!response.ok) {
        const errData = await response.json();
        throw new Error(errData.detail || "Something went wrong");
    }

    return response.json();
}

// -------------------------
// LOGIN FUNCTION
// -------------------------
async function login() {
    const email = document.getElementById("email").value;
    const password = document.getElementById("password").value;

    try {
        const res = await api("/users/login", "POST", { email, password });

        if (res.token) {
            localStorage.setItem("token", res.token);
            localStorage.setItem("role", res.role);

            if (res.role === "manager") window.location.href = "manager.html";
            else if (res.role === "staff") window.location.href = "staff.html";
            else window.location.href = "student.html";
        } else {
            alert("Login failed");
        }
    } catch (err) {
        alert("Login failed: " + err.message);
    }
}

// -------------------------
// REGISTER FUNCTION
// -------------------------
async function register() {
    const full_name = document.getElementById("full_name").value;
    const email = document.getElementById("email").value;
    const password = document.getElementById("password").value;

    try {
        const res = await api("/users/register", "POST", { 
            full_name, 
            email, 
            password, 
            role: "student" 
        });

        alert("Registration successful! You can now log in.");
        window.location.href = "login.html"; // redirect to login page
    } catch (err) {
        alert("Registration failed: " + err.message);
    }
}
