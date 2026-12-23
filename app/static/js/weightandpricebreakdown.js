// Applicable Daily Metal Rates & Last Updated Timestamp (Plain JS — no ORM)
const METAL_RATES = {
  lastUpdated: "08 Dec 2026, 10:30 AM",
  rates: [
    {
      id: "gold-24k",
      label: "Fine Gold (24K / 999)",
      ratePerGram: 13800,
      purityCode: "24K (999)"
    },
    {
      id: "gold-22k",
      label: "Hallmarked Gold (22K / 916)",
      ratePerGram: 12650,
      purityCode: "22K (916)"
    },
    {
      id: "gold-18k",
      label: "Rose / White Gold (18K / 750)",
      ratePerGram: 10350,
      purityCode: "18K (750)"
    },
    {
      id: "silver-925",
      label: "Sterling Silver (925)",
      ratePerGram: 165,
      purityCode: "925 Sterling"
    }
  ]
};

// Jewellery Pieces with Separated Weight, Purity & Itemised Charges
const JEWELLERY_PIECES = [
  {
    id: 1,
    sku: "JN-RG-101",
    name: "Classic Solitaire Diamond Ring",
    iconType: "ring-gold",
    metalType: "Yellow Gold",
    rateId: "gold-22k",
    purity: "22K (916 Fineness)",
    netWeightGrams: 4.85,
    makingChargeType: "12% of Base Metal Value",
    makingChargeRate: 0.12, // 12%
    stoneCharge: 18500,
    stoneDescription: "0.35 ct Natural Solitaire Diamond (VS1 / F)",
    hallmarkFee: 350,
    taxPercent: 0.13 // 13% VAT / GST
  },
  {
    id: 2,
    sku: "JN-NK-208",
    name: "Aurelia Heritage Gold Necklace",
    iconType: "necklace-gold",
    metalType: "Yellow Gold",
    rateId: "gold-22k",
    purity: "22K (916 Fineness)",
    netWeightGrams: 16.40,
    makingChargeType: "14% Handcrafted Filigree Making",
    makingChargeRate: 0.14,
    stoneCharge: 4200,
    stoneDescription: "Natural Emerald Drop & Seed Pearl Accent",
    hallmarkFee: 350,
    taxPercent: 0.13
  },
  {
    id: 3,
    sku: "JN-RG-104",
    name: "Sterling Infinity Silver Band",
    iconType: "ring-silver",
    metalType: "Sterling Silver",
    rateId: "silver-925",
    purity: "925 Sterling Silver (92.5% Fineness)",
    netWeightGrams: 6.20,
    makingChargeType: "Flat Artisanal Crafting Charge",
    flatMakingCharge: 1450,
    stoneCharge: 0,
    stoneDescription: null,
    hallmarkFee: 200,
    taxPercent: 0.13
  },
  {
    id: 4,
    sku: "JN-BR-410",
    name: "18K Rose Gold Sapphire Bracelet",
    iconType: "bracelet-gold",
    metalType: "Rose Gold",
    rateId: "gold-18k",
    purity: "18K (750 Fineness)",
    netWeightGrams: 7.15,
    makingChargeType: "15% Precision Link Making",
    makingChargeRate: 0.15,
    stoneCharge: 9800,
    stoneDescription: "5 Bezel-Set Natural Pink Sapphires (0.45 ct)",
    hallmarkFee: 350,
    taxPercent: 0.13
  }
];

let selectedPieceId = JEWELLERY_PIECES[0].id;

const rateTimestampEl = document.getElementById("rateTimestamp");
const ratesGridEl = document.getElementById("ratesGrid");
const pieceSwitcherEl = document.getElementById("pieceSwitcher");
const breakdownViewEl = document.getElementById("breakdownView");

// Minimalist SVG Icon Helper
function getPieceIcon(type) {
  const isSilver = type.includes("silver");
  const strokeColor = isSilver ? "#8E949E" : "#C5A049";
  const accentFill = isSilver ? "#D5D9E0" : "#EAD59E";

  if (type.startsWith("necklace")) {
    return `
      <svg viewBox="0 0 80 80" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M18 20C18 42 30 56 40 56C50 56 62 42 62 20" stroke="${strokeColor}" stroke-width="4.5" stroke-linecap="round"/>
        <circle cx="40" cy="61" r="6" stroke="${strokeColor}" stroke-width="4" fill="${accentFill}"/>
      </svg>`;
  }
  if (type.startsWith("bracelet")) {
    return `
      <svg viewBox="0 0 80 80" fill="none" xmlns="http://www.w3.org/2000/svg">
        <ellipse cx="40" cy="40" rx="24" ry="16" stroke="${strokeColor}" stroke-width="5"/>
        <circle cx="40" cy="24" r="4" fill="${strokeColor}"/>
      </svg>`;
  }
  return `
    <svg viewBox="0 0 80 80" fill="none" xmlns="http://www.w3.org/2000/svg">
      <circle cx="40" cy="42" r="21" stroke="${strokeColor}" stroke-width="5.5"/>
      <circle cx="40" cy="18" r="5" fill="${accentFill}" stroke="${strokeColor}" stroke-width="3"/>
    </svg>`;
}

// Render Gold & Silver Rates + Last Updated Timestamp
function renderMetalRatesBanner(activeRateId) {
  rateTimestampEl.innerHTML = `
    <span>Rates Last Updated</span>
    <strong>${METAL_RATES.lastUpdated}</strong>
  `;

  ratesGridEl.innerHTML = METAL_RATES.rates
    .map((rate) => {
      const isHighlighted = rate.id === activeRateId;
      const perTola = Math.round(rate.ratePerGram * 11.664);

      return `
        <div class="rate-card ${isHighlighted ? "highlighted" : ""}">
          <div class="rate-metal-name">${rate.label}</div>
          <div class="rate-value">Rs. ${rate.ratePerGram.toLocaleString()} / g</div>
          <div class="rate-unit">Approx. Rs. ${perTola.toLocaleString()} per tola (11.664g)</div>
        </div>
      `;
    })
    .join("");
}

// Render Piece Selector Pills
function renderPieceSwitcher() {
  pieceSwitcherEl.innerHTML = JEWELLERY_PIECES.map(
    (piece) => `
      <button
        type="button"
        class="piece-btn ${piece.id === selectedPieceId ? "active" : ""}"
        onclick="selectPiece(${piece.id})"
      >
        ${piece.name}
      </button>
    `
  ).join("");
}

// Calculate Price Breakdown & Render UI
function renderPriceBreakdown(piece) {
  const applicableRateObj = METAL_RATES.rates.find((r) => r.id === piece.rateId);
  const ratePerGram = applicableRateObj ? applicableRateObj.ratePerGram : 0;

  // Step 1: Base Metal Value = Weight × Applicable Rate
  const baseMetalValue = Math.round(piece.netWeightGrams * ratePerGram);

  // Step 2: Making Charges (percentage or flat)
  const makingCharges = piece.flatMakingCharge
    ? piece.flatMakingCharge
    : Math.round(baseMetalValue * piece.makingChargeRate);

  // Step 3: Stone / Non-Metal Charges + Hallmarking
  const stoneCharge = piece.stoneCharge || 0;
  const hallmarkFee = piece.hallmarkFee || 0;

  // Step 4: Subtotal & Tax
  const subtotal = baseMetalValue + makingCharges + stoneCharge + hallmarkFee;
  const taxAmount = Math.round(subtotal * piece.taxPercent);
  const indicativeTotal = subtotal + taxAmount;

  const stoneRowHtml =
    stoneCharge > 0
      ? `
        <tr>
          <td>
            <span class="charge-title">Gemstone / Non-Metal Components</span>
            <span class="charge-formula">${piece.stoneDescription}</span>
          </td>
          <td class="amount-col">Rs. ${stoneCharge.toLocaleString()}</td>
        </tr>
      `
      : "";

  breakdownViewEl.innerHTML = `
    <!-- Left Column: Piece Identity, Separated Purity & Net Weight -->
    <div class="piece-summary-card">
      <div class="piece-visual" role="img" aria-label="${piece.name}">
        ${getPieceIcon(piece.iconType)}
      </div>

      <h2 class="piece-name">${piece.name}</h2>
      <p class="piece-sku">Reference Code: ${piece.sku} • ${piece.metalType}</p>

      <!-- Acceptance Criterion: Purity/fineness and metal weight displayed separately -->
      <div class="metrics-split">
        <div class="metric-box">
          <span class="metric-label">Purity / Fineness</span>
          <span class="metric-value">${piece.purity}</span>
        </div>
        <div class="metric-box">
          <span class="metric-label">Net Metal Weight</span>
          <span class="metric-value">${piece.netWeightGrams.toFixed(2)} g</span>
        </div>
      </div>

      <div class="applied-rate-note">
        Applicable Rate: <strong>Rs. ${ratePerGram.toLocaleString()} / gram</strong>
        (${applicableRateObj.label}, updated ${METAL_RATES.lastUpdated})
      </div>
    </div>

    <!-- Right Column: Itemised Cost Breakdown & Indicative Price Notice -->
    <div class="invoice-card">
      <div class="invoice-header">
        <h2 class="invoice-title">Itemised Price Calculation</h2>
        <span class="indicative-badge">Indicative Estimate Only</span>
      </div>

      <table class="breakdown-table" aria-label="Itemised Jewellery Price Breakdown">
        <thead>
          <tr>
            <th>Price Component</th>
            <th class="amount-col">Amount (NPR)</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>
              <span class="charge-title">Base Metal Value</span>
              <span class="charge-formula">
                ${piece.netWeightGrams.toFixed(2)} g × Rs. ${ratePerGram.toLocaleString()}/g (${piece.purity})
              </span>
            </td>
            <td class="amount-col">Rs. ${baseMetalValue.toLocaleString()}</td>
          </tr>

          <tr>
            <td>
              <span class="charge-title">Making Charges</span>
              <span class="charge-formula">${piece.makingChargeType}</span>
            </td>
            <td class="amount-col">Rs. ${makingCharges.toLocaleString()}</td>
          </tr>

          ${stoneRowHtml}

          <tr>
            <td>
              <span class="charge-title">Hallmarking &amp; Purity Certification</span>
              <span class="charge-formula">Standard assay &amp; hallmarking fee</span>
            </td>
            <td class="amount-col">Rs. ${hallmarkFee.toLocaleString()}</td>
          </tr>

          <tr class="subtotal-row">
            <td>Subtotal (Before Tax)</td>
            <td class="amount-col">Rs. ${subtotal.toLocaleString()}</td>
          </tr>

          <tr>
            <td>
              <span class="charge-title">Applicable Tax / VAT (${Math.round(piece.taxPercent * 100)}%)</span>
              <span class="charge-formula">Calculated on taxable jewellery value</span>
            </td>
            <td class="amount-col">Rs. ${taxAmount.toLocaleString()}</td>
          </tr>

          <tr class="total-row">
            <td>
              Total Indicative Price
              <span class="total-label-sub">Subject to staff verification at order confirmation</span>
            </td>
            <td class="amount-col">Rs. ${indicativeTotal.toLocaleString()}</td>
          </tr>
        </tbody>
      </table>

      <!-- Acceptance Criterion: Label indicative prices & explain staff confirmation -->
      <div class="staff-notice-box" role="note">
        <div class="staff-notice-title">Indicative Price &amp; Staff Confirmation Policy</div>
        <p class="staff-notice-text">
          All displayed amounts are <strong>indicative prices</strong> calculated from the metal rate recorded at
          <strong>${METAL_RATES.lastUpdated}</strong>. Because bullion rates fluctuate and exact finished piece weights may vary slightly,
          <strong>final order prices must be confirmed by authorised Jewellery Nest staff before order acceptance.</strong>
        </p>
      </div>

      <button
        type="button"
        class="confirm-btn"
        onclick="requestStaffConfirmation('${piece.name.replace(/'/g, "\\'")}', '${piece.sku}', ${indicativeTotal})"
      >
        Request Final Price Confirmation from Authorised Staff
      </button>

      <div id="quoteFeedback" class="quote-feedback hidden"></div>
    </div>
  `;
}

function selectPiece(id) {
  const piece = JEWELLERY_PIECES.find((p) => p.id === id);
  if (!piece) return;

  selectedPieceId = id;
  renderMetalRatesBanner(piece.rateId);
  renderPieceSwitcher();
  renderPriceBreakdown(piece);
}

function requestStaffConfirmation(name, sku, indicativeTotal) {
  const feedbackEl = document.getElementById("quoteFeedback");
  feedbackEl.textContent = `Estimate reference generated for "${name}" (${sku}) at an indicative total of Rs. ${indicativeTotal.toLocaleString()}. An authorised staff member will verify live metal rates and confirm the final binding price before accepting your order.`;
  feedbackEl.classList.remove("hidden");
}

document.getElementById("brandHome").addEventListener("click", (e) => {
  e.preventDefault();
  selectPiece(JEWELLERY_PIECES[0].id);
});

// Boot
selectPiece(JEWELLERY_PIECES[0].id);