async function loadCart() {
    const data = await api("/cart", "GET", null, true);
    const box = document.getElementById("cart-items");

    box.innerHTML = data.items.map(c => `
        <div class="card p-3 mb-2">
            <h5>${c.name}</h5>
            <button class="btn btn-success" onclick="rent('${c.id}')">Rent</button>
        </div>
    `).join("");
}

async function rent(id) {
    const duration = prompt("Enter number of days:");
    if (!duration) return;

    const res = await api("/rentals/create", "POST", {
        equipment_id: id,
        duration: parseInt(duration)
    }, true);

    alert(res.message || "Rented!");
}

loadCart();
