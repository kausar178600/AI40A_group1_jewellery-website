// Current Customer Information

let customer = {
    id: 101,
    name: "Sumit Mandal",
    email: "sumit@gmail.com",
    phone: "9800000000",
    dob: "2002-05-15"
};

// Customer Delivery Addresses

let addresses = [
    {
        id: 1,
        type: "Home",
        receiver: "Sumit Mandal",
        phone: "9800000000",
        province: "Bagmati",
        city: "Kathmandu",
        street: "Maharajgunj",
        details: "Near College",
        isDefault: true
    }
];

let nextAddressId = 2;

// Activity Log

function addActivity(message) {

    let log = document.getElementById("activityLog");

    let entry = document.createElement("p");

    entry.textContent =
        new Date().toLocaleString() +
        " - " + message;

    if (log.innerText === "No activity recorded yet.") {
        log.innerHTML = "";
    }

    log.prepend(entry);
}

// Display Profile

function displayProfile() {

    document.getElementById("fullName").value =
        customer.name;

    document.getElementById("email").value =
        customer.email;

    document.getElementById("phone").value =
        customer.phone;

    document.getElementById("dob").value =
        customer.dob;
}

// Update Profile

document.getElementById("profileForm")
.addEventListener("submit", function(event) {

    event.preventDefault();

    const name =
        document.getElementById("fullName").value.trim();

    const phone =
        document.getElementById("phone").value.trim();

    const dob =
        document.getElementById("dob").value;

    // Validation

    if (!name || !phone) {
        alert("Please complete all required fields.");
        return;
    }

    if (!/^\d{10}$/.test(phone)) {
        alert("Enter a valid 10-digit phone number.");
        return;
    }

    customer.name = name;
    customer.phone = phone;
    customer.dob = dob;

    addActivity("Customer profile updated successfully.");

    alert("Profile updated successfully!");
});

// Open Address Form

function openAddressForm() {

    document.getElementById("addressForm").reset();

    document.getElementById("addressId").value = "";

    document.getElementById("addressFormTitle").innerText =
        "Add Delivery Address";

    document.getElementById("addressModal").style.display =
        "flex";
}

// Close Address Form

function closeAddressForm() {

    document.getElementById("addressModal").style.display =
        "none";
}

// Save Address

document.getElementById("addressForm")
.addEventListener("submit", function(event) {

    event.preventDefault();

    let id =
        document.getElementById("addressId").value;

    let type =
        document.getElementById("addressType").value;

    let receiver =
        document.getElementById("receiverName").value.trim();

    let phone =
        document.getElementById("addressPhone").value.trim();

    let province =
        document.getElementById("province").value.trim();

    let city =
        document.getElementById("city").value.trim();

    let street =
        document.getElementById("street").value.trim();

    let details =
        document.getElementById("houseDetails").value.trim();

    let isDefault =
        document.getElementById("defaultAddress").checked;

    // Required Field Validation

    if (!type || !receiver || !phone ||
        !province || !city || !street) {

        alert("Please fill all required address fields.");
        return;
    }

    // Phone Validation

    if (!/^\d{10}$/.test(phone)) {

        alert("Please enter a valid 10-digit phone number.");
        return;
    }

    // Set default address

    if (isDefault) {
        addresses.forEach(address => {
            address.isDefault = false;
        });
    }

    if (id === "") {

        let newAddress = {
            id: nextAddressId++,
            type,
            receiver,
            phone,
            province,
            city,
            street,
            details,
            isDefault
        };

        addresses.push(newAddress);

        addActivity("Added a new " + type + " delivery address.");

    } else {

        let index = addresses.findIndex(
            address => address.id === Number(id)
        );

        if (index !== -1) {

            addresses[index] = {
                id: Number(id),
                type,
                receiver,
                phone,
                province,
                city,
                street,
                details,
                isDefault
            };

            addActivity("Updated " + type + " delivery address.");
        }
    }

    displayAddresses();

    closeAddressForm();

    alert("Address saved successfully!");

});

// Display Addresses

function displayAddresses() {

    let list = document.getElementById("addressList");

    list.innerHTML = "";

    addresses.forEach(address => {

        let defaultLabel = address.isDefault
            ? `<span class="default-badge">DEFAULT ADDRESS</span>`
            : "";

        let card = document.createElement("div");

        card.className = "address-card";

        let title = document.createElement("h3");
        title.textContent = address.type;

        let badge = document.createElement("div");
        badge.innerHTML = defaultLabel;

        let details = document.createElement("p");

        details.textContent =
            address.receiver + "\n" +
            address.phone + "\n" +
            address.street + ", " +
            address.city + ", " +
            address.province + "\n" +
            address.details;

        details.style.whiteSpace = "pre-line";

        let actions = document.createElement("div");
        actions.className = "address-actions";

        let editButton = document.createElement("button");
        editButton.className = "edit-btn";
        editButton.textContent = "Edit";

        editButton.addEventListener("click", function() {
            editAddress(address.id);
        });

        let deleteButton = document.createElement("button");
        deleteButton.className = "delete-btn";
        deleteButton.textContent = "Delete";

        deleteButton.addEventListener("click", function() {
            deleteAddress(address.id);
        });

        actions.append(editButton, deleteButton);

        card.append(title, badge, details, actions);

        list.appendChild(card);
    });
}

// Edit Address

function editAddress(id) {

    let address = addresses.find(
        item => item.id === id
    );

    if (!address) return;

    document.getElementById("addressId").value =
        address.id;

    document.getElementById("addressType").value =
        address.type;

    document.getElementById("receiverName").value =
        address.receiver;

    document.getElementById("addressPhone").value =
        address.phone;

    document.getElementById("province").value =
        address.province;

    document.getElementById("city").value =
        address.city;

    document.getElementById("street").value =
        address.street;

    document.getElementById("houseDetails").value =
        address.details;

    document.getElementById("defaultAddress").checked =
        address.isDefault;

    document.getElementById("addressFormTitle").innerText =
        "Edit Delivery Address";

    document.getElementById("addressModal").style.display =
        "flex";
}

// Delete Address

function deleteAddress(id) {

    let address = addresses.find(
        item => item.id === id
    );

    if (!address) return;

    if (confirm("Are you sure you want to delete this address?")) {

        addresses = addresses.filter(
            item => item.id !== id
        );

        addActivity(
            "Removed " + address.type + " delivery address."
        );

        displayAddresses();
    }
}

// Initialize

displayProfile();
displayAddresses();