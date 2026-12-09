// JewelNest Jewellery Products

const products = [

    {
        id: 1,
        name: "Gold Diamond Ring",
        material: "Gold",
        category: "Ring",
        purity: "22K",
        price: 85000,
        available: true,
        date: "2026-12-01",
        image: "https://images.unsplash.com/photo-1605100804763-247f67b3557e?w=600"
    },

    {
        id: 2,
        name: "Silver Necklace",
        material: "Silver",
        category: "Necklace",
        purity: "N/A",
        price: 12000,
        available: true,
        date: "2026-11-25",
        image: "https://images.unsplash.com/photo-1599643478518-a784e5dc4c8f?w=600"
    },

    {
        id: 3,
        name: "Gold Wedding Bangle",
        material: "Gold",
        category: "Bangle",
        purity: "24K",
        price: 150000,
        available: true,
        date: "2026-12-05",
        image: "https://images.unsplash.com/photo-1611652022419-a9419f74343d?w=600"
    },

    {
        id: 4,
        name: "Diamond Earrings",
        material: "Diamond",
        category: "Earring",
        purity: "18K",
        price: 65000,
        available: false,
        date: "2026-11-20",
        image: "https://images.unsplash.com/photo-1535632066927-ab7c9ab60908?w=600"
    },

    {
        id: 5,
        name: "Gold Bracelet",
        material: "Gold",
        category: "Bracelet",
        purity: "18K",
        price: 45000,
        available: true,
        date: "2026-12-07",
        image: "https://images.unsplash.com/photo-1611591437281-460bfbe1220a?w=600"
    },

    {
        id: 6,
        name: "Silver Ring",
        material: "Silver",
        category: "Ring",
        purity: "N/A",
        price: 8000,
        available: true,
        date: "2026-10-15",
        image: "https://images.unsplash.com/photo-1603561591411-07134e71a2a9?w=600"
    },

    {
        id: 7,
        name: "Gold Necklace",
        material: "Gold",
        category: "Necklace",
        purity: "22K",
        price: 110000,
        available: true,
        date: "2026-12-08",
        image: "https://images.unsplash.com/photo-1617038220319-276d3cfab638?w=600"
    },

    {
        id: 8,
        name: "Gold Earrings",
        material: "Gold",
        category: "Earring",
        purity: "16K",
        price: 25000,
        available: false,
        date: "2026-09-10",
        image: "https://images.unsplash.com/photo-1630019852942-f89202989a59?w=600"
    }

];

// HTML Elements

const searchInput = document.getElementById("searchInput");
const productGrid = document.getElementById("productGrid");
const resultCount = document.getElementById("resultCount");
const noResults = document.getElementById("noResults");

let activeFilters = false;

// Search Products

function getFilteredProducts() {

    let result = [...products];

    // Search by name and keywords

    let search = searchInput.value.toLowerCase().trim();

    if (search) {

        result = result.filter(product =>

            product.name.toLowerCase().includes(search) ||

            product.material.toLowerCase().includes(search) ||

            product.category.toLowerCase().includes(search) ||

            product.purity.toLowerCase().includes(search)

        );
    }

    if (activeFilters) {

        // Material Filter

        let materials = Array.from(
            document.querySelectorAll('input[name="material"]:checked')
        ).map(input => input.value);

        if (materials.length > 0) {
            result = result.filter(product =>
                materials.includes(product.material)
            );
        }

        // Category Filter

        let categories = Array.from(
            document.querySelectorAll('input[name="category"]:checked')
        ).map(input => input.value);

        if (categories.length > 0) {
            result = result.filter(product =>
                categories.includes(product.category)
            );
        }

        // Purity Filter

        let purities = Array.from(
            document.querySelectorAll('input[name="purity"]:checked')
        ).map(input => input.value);

        if (purities.length > 0) {
            result = result.filter(product =>
                purities.includes(product.purity)
            );
        }

        // Price Filter

        let min = document.getElementById("minPrice").value;
        let max = document.getElementById("maxPrice").value;

        if (min !== "") {
            result = result.filter(product =>
                product.price >= Number(min)
            );
        }

        if (max !== "") {
            result = result.filter(product =>
                product.price <= Number(max)
            );
        }

        // Availability Filter

        let available =
            document.getElementById("availableOnly").checked;

        if (available) {
            result = result.filter(product =>
                product.available === true
            );
        }
    }

    return result;
}

// Sort Products

function sortProducts(result) {

    let sort = document.getElementById("sortSelect").value;

    if (sort === "low") {
        result.sort((a, b) => a.price - b.price);
    }

    else if (sort === "high") {
        result.sort((a, b) => b.price - a.price);
    }

    else if (sort === "newest") {
        result.sort((a, b) =>
            new Date(b.date) - new Date(a.date)
        );
    }

    return result;
}

// Display Products

function displayProducts() {

    let result = getFilteredProducts();

    result = sortProducts(result);

    productGrid.innerHTML = "";

    resultCount.innerText =
        "Showing " + result.length + " of " +
        products.length + " products";

    noResults.style.display =
        result.length === 0 ? "block" : "none";

    productGrid.style.display =
        result.length === 0 ? "none" : "grid";

    result.forEach(product => {

        let card = document.createElement("div");

        card.className = "product-card";

        let imageBox = document.createElement("div");
        imageBox.className = "product-image";

        let img = document.createElement("img");
        img.src = product.image;
        img.alt = product.name;
        img.loading = "lazy";

        imageBox.appendChild(img);

        let info = document.createElement("div");
        info.className = "product-info";

        let title = document.createElement("h3");
        title.textContent = product.name;

        let material = document.createElement("p");
        material.textContent = "Material: " + product.material;

        let category = document.createElement("p");
        category.textContent = "Category: " + product.category;

        let purity = document.createElement("p");
        purity.textContent = "Purity: " + product.purity;

        let price = document.createElement("div");
        price.className = "price";
        price.textContent = "NPR " + product.price.toLocaleString("en-IN");

        let stock = document.createElement("p");
        stock.className = product.available ? "stock" : "stock out-stock";
        stock.textContent = product.available ? "In Stock" : "Out of Stock";

        let view = document.createElement("button");
        view.className = "view-btn";
        view.textContent = "View Details";

        view.addEventListener("click", () => {
            alert(
                "Product: " + product.name +
                "\nPrice: NPR " + product.price.toLocaleString("en-IN")
            );
        });

        info.append(
            title,
            material,
            category,
            purity,
            price,
            stock,
            view
        );

        card.append(imageBox, info);

        productGrid.appendChild(card);
    });

    displayActiveFilters();
}

// Apply Filters

document.getElementById("applyFilters")
.addEventListener("click", function() {

    activeFilters = true;

    displayProducts();

});

// Search Button

document.getElementById("searchBtn")
.addEventListener("click", displayProducts);

// Search while typing

searchInput.addEventListener("input", displayProducts);

// Sort

document.getElementById("sortSelect")
.addEventListener("change", displayProducts);

// Clear All Filters

document.getElementById("clearFilters")
.addEventListener("click", clearFilters);

function clearFilters() {

    document.querySelectorAll(
        'input[type="checkbox"]'
    ).forEach(input => {
        input.checked = false;
    });

    document.getElementById("minPrice").value = "";

    document.getElementById("maxPrice").value = "";

    searchInput.value = "";

    document.getElementById("sortSelect").value = "default";

    activeFilters = false;

    displayProducts();
}

// Display Active Filter Tags

function displayActiveFilters() {

    let container = document.getElementById("activeFilters");

    container.innerHTML = "";

    let selected = document.querySelectorAll(
        'input[type="checkbox"]:checked'
    );

    selected.forEach(input => {

        let tag = document.createElement("span");

        tag.className = "filter-tag";

        tag.textContent = "✕ " + (
            input.value || "In Stock"
        );

        tag.addEventListener("click", () => {
            input.checked = false;
            displayProducts();
        });

        container.appendChild(tag);
    });

    if (document.getElementById("minPrice").value) {
        addPriceTag("Min: NPR " +
            document.getElementById("minPrice").value,
            "minPrice"
        );
    }

    if (document.getElementById("maxPrice").value) {
        addPriceTag("Max: NPR " +
            document.getElementById("maxPrice").value,
            "maxPrice"
        );
    }
}

function addPriceTag(label, inputId) {

    let tag = document.createElement("span");

    tag.className = "filter-tag";

    tag.textContent = "✕ " + label;

    tag.addEventListener("click", () => {
        document.getElementById(inputId).value = "";
        displayProducts();
    });

    document.getElementById("activeFilters")
        .appendChild(tag);
}

// Initial Display

displayProducts();