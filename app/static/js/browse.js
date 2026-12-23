// Available categories & collections from User Story
const CATEGORIES = [
  { id: "all", label: "All Jewellery" },
  { id: "gold", label: "Gold" },
  { id: "silver", label: "Silver" },
  { id: "rings", label: "Rings" },
  { id: "necklaces", label: "Necklaces" },
  { id: "earrings", label: "Earrings" },
  { id: "bracelets", label: "Bracelets" },
  { id: "bangles", label: "Bangles" },
  { id: "wedding", label: "Wedding Collections" }
];

// Plain in-memory product catalog (No ORM)
const JEWELLERY_ITEMS = [
  {
    id: 1,
    name: "Classic Solitaire Band",
    categories: ["gold", "rings", "wedding"],
    material: "22K Gold",
    price: 18500,
    availability: "In Stock",
    iconType: "ring-gold"
  },
  {
    id: 2,
    name: "Sterling Infinity Ring",
    categories: ["silver", "rings"],
    material: "925 Sterling Silver",
    price: 4500,
    availability: "In Stock",
    iconType: "ring-silver"
  },
  {
    id: 3,
    name: "Aurelia Heritage Pendant",
    categories: ["gold", "necklaces", "wedding"],
    material: "22K Gold",
    price: 34000,
    availability: "In Stock",
    iconType: "necklace-gold"
  },
  {
    id: 4,
    name: "Moonlit Drop Earrings",
    categories: ["silver", "earrings"],
    material: "925 Sterling Silver",
    price: 5200,
    availability: "Out of Stock",
    iconType: "earring-silver"
  },
  {
    id: 5,
    name: "Royal Bridal Choker Set",
    categories: ["gold", "necklaces", "wedding"],
    material: "22K Gold",
    price: 48500,
    availability: "In Stock",
    iconType: "necklace-gold"
  },
  {
    id: 6,
    name: "Delicate Chain Bracelet",
    categories: ["gold", "bracelets"],
    material: "18K Rose Gold",
    price: 14200,
    availability: "In Stock",
    iconType: "bracelet-gold"
  },
  {
    id: 7,
    name: "Lotus Filigree Studs",
    categories: ["gold", "earrings", "wedding"],
    material: "Gold Plated Silver",
    price: 6800,
    availability: "In Stock",
    iconType: "earring-gold"
  },
  {
    id: 8,
    name: "Woven Cuff Bracelet",
    categories: ["silver", "bracelets"],
    material: "925 Sterling Silver",
    price: 7500,
    availability: "Out of Stock",
    iconType: "bracelet-silver"
  }
];

// Application Filter State
const state = {
  category: "all",
  material: "all",
  availability: "all",
  maxPrice: 50000,
  searchQuery: ""
};

// DOM Elements
const categoryPillsEl = document.getElementById("categoryPills");
const categorySelectEl = document.getElementById("categorySelect");
const materialSelectEl = document.getElementById("materialSelect");
const availabilitySelectEl = document.getElementById("availabilitySelect");
const priceRangeEl = document.getElementById("priceRange");
const priceValueEl = document.getElementById("priceValue");
const searchInputEl = document.getElementById("searchInput");
const productsGridEl = document.getElementById("productsGrid");
const currentHeadingEl = document.getElementById("currentHeading");
const resultCountEl = document.getElementById("resultCount");
const resetFiltersBtn = document.getElementById("resetFiltersBtn");

// Generate clean SVG graphics for product cards
function getProductIllustration(type) {
  const isSilver = type.includes("silver");
  const strokeColor = isSilver ? "#8E949E" : "#C5A049";

  if (type.startsWith("necklace")) {
    return `
      <svg viewBox="0 0 80 80" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
        <path d="M18 22C18 42 30 56 40 56C50 56 62 42 62 22" stroke="${strokeColor}" stroke-width="4.5" stroke-linecap="round"/>
        <circle cx="40" cy="61" r="6" stroke="${strokeColor}" stroke-width="4"/>
      </svg>`;
  }
  if (type.startsWith("earring")) {
    return `
      <svg viewBox="0 0 80 80" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
        <circle cx="28" cy="44" r="11" stroke="${strokeColor}" stroke-width="4.5"/>
        <line x1="28" y1="22" x2="28" y2="33" stroke="${strokeColor}" stroke-width="4" stroke-linecap="round"/>
        <circle cx="52" cy="44" r="11" stroke="${strokeColor}" stroke-width="4.5"/>
        <line x1="52" y1="22" x2="52" y2="33" stroke="${strokeColor}" stroke-width="4" stroke-linecap="round"/>
      </svg>`;
  }
  if (type.startsWith("bracelet")) {
    return `
      <svg viewBox="0 0 80 80" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
        <ellipse cx="40" cy="40" rx="24" ry="16" stroke="${strokeColor}" stroke-width="5"/>
        <circle cx="40" cy="24" r="4" fill="${strokeColor}"/>
      </svg>`;
  }
  return `
    <svg viewBox="0 0 80 80" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
      <circle cx="40" cy="40" r="21" stroke="${strokeColor}" stroke-width="5.5"/>
    </svg>`;
}

// Initialize Category Pills & Dropdown
function initCategoryControls() {
  categoryPillsEl.innerHTML = "";
  categorySelectEl.innerHTML = "";

  CATEGORIES.forEach((cat) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `pill-btn ${state.category === cat.id ? "active" : ""}`;
    btn.textContent = cat.label;
    btn.dataset.category = cat.id;
    btn.addEventListener("click", () => selectCategory(cat.id));
    categoryPillsEl.appendChild(btn);

    const option = document.createElement("option");
    option.value = cat.id;
    option.textContent = cat.label;
    categorySelectEl.appendChild(option);
  });
}

// Update active category across UI controls
function selectCategory(categoryId) {
  state.category = categoryId;
  categorySelectEl.value = categoryId;

  const selectedCat = CATEGORIES.find((c) => c.id === categoryId);
  currentHeadingEl.textContent = selectedCat ? selectedCat.label : "All Jewellery";

  document.querySelectorAll(".pill-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.category === categoryId);
  });

  renderProducts();
}

// Filter products and render cards or helpful empty message
function renderProducts() {
  const filtered = JEWELLERY_ITEMS.filter((item) => {
    const matchesCategory =
      state.category === "all" || item.categories.includes(state.category);
    const matchesMaterial =
      state.material === "all" || item.material === state.material;
    const matchesAvailability =
      state.availability === "all" || item.availability === state.availability;
    const matchesPrice = item.price <= state.maxPrice;
    const matchesSearch =
      item.name.toLowerCase().includes(state.searchQuery.toLowerCase()) ||
      item.material.toLowerCase().includes(state.searchQuery.toLowerCase());

    return (
      matchesCategory &&
      matchesMaterial &&
      matchesAvailability &&
      matchesPrice &&
      matchesSearch
    );
  });

  resultCountEl.textContent = `Showing ${filtered.length} ${
    filtered.length === 1 ? "piece" : "pieces"
  }`;

  if (filtered.length === 0) {
    const selectedCat = CATEGORIES.find((c) => c.id === state.category);
    const categoryName = selectedCat ? selectedCat.label : "this selection";

    productsGridEl.innerHTML = `
      <div class="empty-state">
        <h3>No jewellery pieces found in "${categoryName}"</h3>
        <p>
          We currently don't have pieces matching your selected category or filter criteria.
          Try exploring another collection or resetting your filters.
        </p>
        <button type="button" class="pill-btn active" onclick="resetAllFilters()">
          View All Jewellery
        </button>
      </div>
    `;
    return;
  }

  productsGridEl.innerHTML = filtered
    .map((item) => {
      const isAvailable = item.availability === "In Stock";
      const badgeClass = isAvailable ? "in-stock" : "out-of-stock";

      return `
        <article class="product-card">
          <div class="product-img-box" role="img" aria-label="${item.name} image">
            ${getProductIllustration(item.iconType)}
          </div>
          <h3 class="product-name">${item.name}</h3>
          <p class="product-material">Material: ${item.material}</p>
          <div class="product-footer">
            <span class="product-price">Rs. ${item.price.toLocaleString()}</span>
            <span class="availability-badge ${badgeClass}">${item.availability}</span>
          </div>
        </article>
      `;
    })
    .join("");
}

// Reset all filters to default
function resetAllFilters() {
  state.category = "all";
  state.material = "all";
  state.availability = "all";
  state.maxPrice = 50000;
  state.searchQuery = "";

  materialSelectEl.value = "all";
  availabilitySelectEl.value = "all";
  priceRangeEl.value = 50000;
  priceValueEl.textContent = "Up to Rs. 50,000";
  searchInputEl.value = "";

  selectCategory("all");
}

// Event Listeners
categorySelectEl.addEventListener("change", (e) => selectCategory(e.target.value));

materialSelectEl.addEventListener("change", (e) => {
  state.material = e.target.value;
  renderProducts();
});

availabilitySelectEl.addEventListener("change", (e) => {
  state.availability = e.target.value;
  renderProducts();
});

priceRangeEl.addEventListener("input", (e) => {
  state.maxPrice = Number(e.target.value);
  priceValueEl.textContent = `Up to Rs. ${state.maxPrice.toLocaleString()}`;
  renderProducts();
});

searchInputEl.addEventListener("input", (e) => {
  state.searchQuery = e.target.value.trim();
  renderProducts();
});

resetFiltersBtn.addEventListener("click", resetAllFilters);

document.getElementById("brandHome").addEventListener("click", (e) => {
  e.preventDefault();
  resetAllFilters();
});

// Boot Application
initCategoryControls();
renderProducts();