// Plain JS Jewellery Dataset (No ORM)
const JEWELLERY_PIECES = [
  {
    id: 1,
    sku: "JN-RG-101",
    name: "Classic Solitaire Diamond Ring",
    material: "Gold",
    purity: "22K (916 Hallmarked)",
    netWeight: "4.85 g",
    sizeLabel: "Available Ring Sizes",
    sizesOrDimensions: ["US 6", "US 7", "US 8", "US 9"],
    price: 38500,
    availability: "In Stock",
    description:
      "Handcrafted 22K gold band featuring a four-prong crown setting that holds a round brilliant diamond for clear light reflection and daily comfort.",
    nonMetalComponents: {
      type: "Natural Solitaire Diamond",
      details: "0.35 ct, Round Brilliant Cut, VS1 Clarity, F Color"
    },
    photos: [
      { label: "Front View", view: "front", iconType: "ring-gold" },
      { label: "Side Profile", view: "side", iconType: "ring-gold" },
      { label: "Setting Detail", view: "detail", iconType: "ring-gold" }
    ]
  },
  {
    id: 2,
    sku: "JN-RG-104",
    name: "Sterling Infinity Band",
    material: "Sterling Silver",
    purity: "925 Sterling Silver",
    netWeight: "3.20 g",
    sizeLabel: "Available Ring Sizes",
    sizesOrDimensions: ["US 5", "US 6", "US 7", "US 8"],
    price: 4500,
    availability: "In Stock",
    description:
      "Minimalist solid 925 sterling silver band with a smooth inner contour and protective polish. Contains no gemstones or non-metal parts.",
    nonMetalComponents: null,
    photos: [
      { label: "Front View", view: "front", iconType: "ring-silver" },
      { label: "Side Profile", view: "side", iconType: "ring-silver" },
      { label: "Band Finish", view: "detail", iconType: "ring-silver" }
    ]
  },
  {
    id: 3,
    sku: "JN-NK-208",
    name: "Aurelia Emerald Drop Necklace",
    material: "Gold",
    purity: "22K (916 Hallmarked)",
    netWeight: "18.40 g",
    sizeLabel: "Chain Length & Pendant Dimensions (24mm × 14mm)",
    sizesOrDimensions: ["16 in", "18 in"],
    price: 46000,
    availability: "In Stock",
    description:
      "Fine 22K gold chain paired with a teardrop emerald pendant framed in delicate goldwork and fitted with a secure clasp.",
    nonMetalComponents: {
      type: "Natural Emerald Gemstone",
      details: "1.40 ct Pear-Cut Emerald, Minor Oil Clarity Enhancement"
    },
    photos: [
      { label: "Full View", view: "front", iconType: "necklace-gold" },
      { label: "Clasp & Chain", view: "side", iconType: "necklace-gold" },
      { label: "Pendant Detail", view: "detail", iconType: "necklace-gold" }
    ]
  },
  {
    id: 4,
    sku: "JN-ER-302",
    name: "Moonlit Pearl Drop Earrings",
    material: "Sterling Silver",
    purity: "925 Sterling Silver",
    netWeight: "5.60 g (Pair)",
    sizeLabel: "Dimensions",
    sizesOrDimensions: ["32mm Drop × 10mm Width"],
    price: 5200,
    availability: "Out of Stock",
    description:
      "Sterling silver drop earrings featuring cultured freshwater pearls suspended from textured silver mounts.",
    nonMetalComponents: {
      type: "Cultured Freshwater Pearls",
      details: "Pair of 9.5mm Round White Pearls, High Luster"
    },
    photos: [
      { label: "Pair Front", view: "front", iconType: "earring-silver" },
      { label: "Ear Wire View", view: "side", iconType: "earring-silver" },
      { label: "Pearl Close-Up", view: "detail", iconType: "earring-silver" }
    ]
  }
];

// Detail View State
const state = {
  selectedId: JEWELLERY_PIECES[0].id,
  activePhotoIndex: 0,
  selectedSize: JEWELLERY_PIECES[0].sizesOrDimensions[0]
};

const pieceSwitcherEl = document.getElementById("pieceSwitcher");
const detailViewEl = document.getElementById("detailView");

// SVG Photograph Illustrations
function getProductPhoto(iconType, view = "front") {
  const isSilver = iconType.includes("silver");
  const strokeColor = isSilver ? "#8E949E" : "#C5A049";
  const fillAccent = isSilver ? "#D5D9E0" : "#EAD59E";

  if (iconType.startsWith("necklace")) {
    if (view === "detail") {
      return `
        <svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
          <line x1="50" y1="10" x2="50" y2="34" stroke="${strokeColor}" stroke-width="4"/>
          <circle cx="50" cy="54" r="18" stroke="${strokeColor}" stroke-width="5" fill="${fillAccent}"/>
          <circle cx="50" cy="54" r="7" fill="#2E6B3E"/>
        </svg>`;
    }
    return `
      <svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M22 24C22 50 36 68 50 68C64 68 78 50 78 24" stroke="${strokeColor}" stroke-width="5" stroke-linecap="round"/>
        <circle cx="50" cy="74" r="8" stroke="${strokeColor}" stroke-width="4.5" fill="${fillAccent}"/>
      </svg>`;
  }

  if (iconType.startsWith("earring")) {
    return `
      <svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
        <circle cx="35" cy="56" r="13" stroke="${strokeColor}" stroke-width="5" fill="${fillAccent}"/>
        <path d="M35 26C35 20 42 20 42 27V43" stroke="${strokeColor}" stroke-width="4" stroke-linecap="round"/>
        <circle cx="65" cy="56" r="13" stroke="${strokeColor}" stroke-width="5" fill="${fillAccent}"/>
        <path d="M65 26C65 20 72 20 72 27V43" stroke="${strokeColor}" stroke-width="4" stroke-linecap="round"/>
      </svg>`;
  }

  if (view === "side") {
    return `
      <svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
        <ellipse cx="50" cy="54" rx="16" ry="26" stroke="${strokeColor}" stroke-width="6"/>
        <polygon points="42,24 58,24 54,14 46,14" fill="${fillAccent}" stroke="${strokeColor}" stroke-width="3"/>
      </svg>`;
  }
  if (view === "detail") {
    return `
      <svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
        <circle cx="50" cy="50" r="24" stroke="${strokeColor}" stroke-width="6" stroke-dasharray="10 4"/>
        <polygon points="50,32 64,50 50,68 36,50" fill="${fillAccent}" stroke="${strokeColor}" stroke-width="3.5"/>
      </svg>`;
  }
  return `
    <svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
      <circle cx="50" cy="52" r="25" stroke="${strokeColor}" stroke-width="6.5"/>
      <circle cx="50" cy="24" r="6" fill="${fillAccent}" stroke="${strokeColor}" stroke-width="3.5"/>
    </svg>`;
}

function renderPieceSwitcher() {
  pieceSwitcherEl.innerHTML = JEWELLERY_PIECES.map(
    (piece) => `
      <button
        type="button"
        class="piece-btn ${piece.id === state.selectedId ? "active" : ""}"
        onclick="selectPiece(${piece.id})"
      >
        ${piece.name}
      </button>
    `
  ).join("");
}

function selectPiece(id) {
  const piece = JEWELLERY_PIECES.find((item) => item.id === id);
  if (!piece) return;

  state.selectedId = piece.id;
  state.activePhotoIndex = 0;
  state.selectedSize = piece.sizesOrDimensions[0];

  renderPieceSwitcher();
  renderDetailView(piece);
}

function selectPhoto(index) {
  state.activePhotoIndex = index;
  const piece = JEWELLERY_PIECES.find((item) => item.id === state.selectedId);
  if (piece) renderDetailView(piece);
}

function selectSize(size) {
  state.selectedSize = size;
  const piece = JEWELLERY_PIECES.find((item) => item.id === state.selectedId);
  if (piece) renderDetailView(piece);
}

function prepareShopInquiry(name, sku) {
  const feedbackEl = document.getElementById("inquiryFeedback");
  const sizeText = state.selectedSize ? ` — Option: ${state.selectedSize}` : "";
  feedbackEl.textContent = `Shop inquiry ready for "${name}" (${sku}${sizeText}). Share this reference code when contacting Jewellery Nest.`;
  feedbackEl.classList.remove("hidden");
}

function renderDetailView(piece) {
  const isInStock = piece.availability === "In Stock";
  const badgeClass = isInStock ? "in-stock" : "out-of-stock";
  const currentPhoto = piece.photos[state.activePhotoIndex];

  const nonMetalBlock = piece.nonMetalComponents
    ? `
      <div class="gemstone-card">
        <h3 class="gemstone-title">Gemstone &amp; Non-Metal Components</h3>
        <div class="specs-grid">
          <div class="spec-item">
            <span class="spec-label">Component</span>
            <span class="spec-value">${piece.nonMetalComponents.type}</span>
          </div>
          <div class="spec-item">
            <span class="spec-label">Details</span>
            <span class="spec-value">${piece.nonMetalComponents.details}</span>
          </div>
        </div>
      </div>
    `
    : "";

  const sizeOrDimensionBlock =
    piece.sizesOrDimensions.length > 1
      ? `
        <div class="size-selector-group">
          <span class="spec-label">${piece.sizeLabel}</span>
          <div class="size-pills">
            ${piece.sizesOrDimensions
              .map(
                (item) => `
                <button
                  type="button"
                  class="size-chip ${state.selectedSize === item ? "selected" : ""}"
                  onclick="selectSize('${item}')"
                >
                  ${item}
                </button>
              `
              )
              .join("")}
          </div>
        </div>
      `
      : `
        <div class="size-selector-group">
          <span class="spec-label">${piece.sizeLabel}</span>
          <span class="spec-value">${piece.sizesOrDimensions[0]}</span>
        </div>
      `;

  detailViewEl.innerHTML = `
    <div class="detail-grid">
      <!-- Photographs -->
      <div class="gallery-section">
        <div class="main-photo-stage" role="img" aria-label="${piece.name} - ${currentPhoto.label}">
          ${getProductPhoto(currentPhoto.iconType, currentPhoto.view)}
          <span class="photo-caption">${currentPhoto.label}</span>
        </div>

        <div class="thumbnail-row">
          ${piece.photos
            .map(
              (photo, idx) => `
              <button
                type="button"
                class="thumb-btn ${idx === state.activePhotoIndex ? "active" : ""}"
                onclick="selectPhoto(${idx})"
                aria-label="Show ${photo.label}"
              >
                ${getProductPhoto(photo.iconType, photo.view)}
                <span>${photo.label}</span>
              </button>
            `
            )
            .join("")}
        </div>
      </div>

      <!-- Detailed Jewellery Information -->
      <div class="info-section">
        <div class="detail-header-row">
          <div>
            <h1 class="detail-title">${piece.name}</h1>
            <p class="detail-sku">SKU: ${piece.sku}</p>
          </div>
          <span class="availability-badge ${badgeClass}">${piece.availability}</span>
        </div>

        <div class="detail-price">Rs. ${piece.price.toLocaleString()}</div>

        <p class="detail-description">${piece.description}</p>

        <div class="specs-card">
          <h2 class="specs-heading">Specifications</h2>
          <div class="specs-grid">
            <div class="spec-item">
              <span class="spec-label">Material</span>
              <span class="spec-value">${piece.material}</span>
            </div>
            <div class="spec-item">
              <span class="spec-label">Purity</span>
              <span class="spec-value">${piece.purity}</span>
            </div>
            <div class="spec-item">
              <span class="spec-label">Net Weight</span>
              <span class="spec-value">${piece.netWeight}</span>
            </div>
            <div class="spec-item">
              <span class="spec-label">Availability</span>
              <span class="spec-value">${piece.availability}</span>
            </div>
          </div>

          ${sizeOrDimensionBlock}
        </div>

        ${nonMetalBlock}

        <div class="inquiry-box">
          <button
            type="button"
            class="contact-shop-btn"
            onclick="prepareShopInquiry('${piece.name.replace(/'/g, "\\'")}', '${piece.sku}')"
          >
            ${isInStock ? "Contact Shop About This Piece" : "Ask About Availability"}
          </button>
          <div id="inquiryFeedback" class="inquiry-feedback hidden"></div>
        </div>
      </div>
    </div>
  `;
}

document.getElementById("brandHome").addEventListener("click", (e) => {
  e.preventDefault();
  selectPiece(JEWELLERY_PIECES[0].id);
});

// Boot
renderPieceSwitcher();
renderDetailView(JEWELLERY_PIECES[0]);