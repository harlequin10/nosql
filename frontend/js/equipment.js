async function loadEquipment() {
    const list = document.getElementById("equipment-list");
    const data = await api("/equipment");

    list.innerHTML = data.map(item => `
        <div class="col-md-4">
            <div class="card p-3 mb-3">
                <h5>${item.name}</h5>
                <p>${item.description}</p>
                <p>₱${item.price}</p>
                <p>Available: ${item.count}</p>
                <button class="btn btn-primary" onclick="addToCart('${item.id}')">Add to Cart</button>
            </div>
        </div>
    `).join("");
}

async function addToCart(id) {
    const res = await api("/cart/add", "POST", { equipment_id: id }, true);
    alert(res.message || "Added to cart");
}

loadEquipment();
