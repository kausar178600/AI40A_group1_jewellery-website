// Staff Data

let staff = [
    {
        id: 1,
        name: "Ram Sharma",
        email: "ram@gmail.com",
        role: "Manager",
        status: "Active"
    },
    {
        id: 2,
        name: "Sita Yadav",
        email: "sita@gmail.com",
        role: "Sales Staff",
        status: "Active"
    },
    {
        id: 3,
        name: "Hari Thapa",
        email: "hari@gmail.com",
        role: "Inventory Staff",
        status: "Active"
    }
];

let nextId = 4;

// Role Permissions

const permissions = {
    "Manager": [
        "Dashboard",
        "Customers",
        "Orders",
        "Inventory",
        "Reports"
    ],

    "Sales Staff": [
        "Customers",
        "Orders"
    ],

    "Inventory Staff": [
        "Inventory"
    ]
};

// Display Staff

function displayStaff() {

    let table = document.getElementById("staffTable");

    table.innerHTML = "";

    staff.forEach((person) => {

        table.innerHTML += `
            <tr>
                <td>${person.id}</td>
                <td>${escapeHTML(person.name)}</td>
                <td>${escapeHTML(person.email)}</td>
                <td>${escapeHTML(person.role)}</td>

                <td>
                    <span class="status ${person.status}">
                        ${person.status}
                    </span>
                </td>

                <td>
                    <button class="edit-btn"
                        onclick="editStaff(${person.id})">
                        Edit
                    </button>

                    <button class="delete-btn"
                        onclick="deleteStaff(${person.id})">
                        Delete
                    </button>
                </td>
            </tr>
        `;
    });

    updateStatistics();
}

// Prevent HTML injection in displayed text

function escapeHTML(value) {
    return String(value).replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[char]);
}

// Statistics

function updateStatistics() {

    document.getElementById("totalStaff").innerText =
        staff.length;

    document.getElementById("totalManagers").innerText =
        staff.filter(s => s.role === "Manager").length;

    document.getElementById("totalSales").innerText =
        staff.filter(s => s.role === "Sales Staff").length;

    document.getElementById("totalInventory").innerText =
        staff.filter(s => s.role === "Inventory Staff").length;
}

// Open Form

function openForm() {

    document.getElementById("staffForm").reset();

    document.getElementById("staffId").value = "";

    document.getElementById("formTitle").innerText =
        "Add New Staff";

    document.getElementById("staffModal").style.display =
        "flex";
}

// Close Form

function closeForm() {

    document.getElementById("staffModal").style.display =
        "none";
}

// Save Staff

document.getElementById("staffForm")
.addEventListener("submit", function(event) {

    event.preventDefault();

    let id = document.getElementById("staffId").value;

    let name = document.getElementById("staffName").value.trim();

    let email = document.getElementById("staffEmail").value.trim();

    let role = document.getElementById("staffRole").value;

    let status = document.getElementById("staffStatus").value;

    if (!name || !email || !role) {
        alert("Please complete all required fields.");
        return;
    }

    let duplicate = staff.some(person =>
        person.email.toLowerCase() === email.toLowerCase() &&
        person.id !== Number(id)
    );

    if (duplicate) {
        alert("This email address already exists.");
        return;
    }

    if (id === "") {

        let newStaff = {
            id: nextId++,
            name,
            email,
            role,
            status
        };

        staff.push(newStaff);

        addActivity(
            "Created staff account: " + name +
            " with role " + role
        );

    } else {

        let index = staff.findIndex(person =>
            person.id === Number(id)
        );

        if (index !== -1) {

            let oldRole = staff[index].role;

            staff[index] = {
                id: Number(id),
                name,
                email,
                role,
                status
            };

            addActivity(
                "Updated " + name +
                ". Previous role: " + oldRole +
                ", New role: " + role
            );
        }
    }

    displayStaff();

    closeForm();
});

// Edit Staff

function editStaff(id) {

    let person = staff.find(s => s.id === id);

    if (!person) return;

    document.getElementById("staffId").value = person.id;

    document.getElementById("staffName").value = person.name;

    document.getElementById("staffEmail").value = person.email;

    document.getElementById("staffRole").value = person.role;

    document.getElementById("staffStatus").value = person.status;

    document.getElementById("formTitle").innerText =
        "Update Staff Account";

    document.getElementById("staffModal").style.display =
        "flex";
}

// Delete Staff

function deleteStaff(id) {

    let person = staff.find(s => s.id === id);

    if (!person) return;

    if (confirm("Are you sure you want to delete this staff account?")) {

        staff = staff.filter(s => s.id !== id);

        addActivity(
            "Deleted staff account: " + person.name
        );

        displayStaff();
    }
}

// Activity Log

function addActivity(message) {

    let log = document.getElementById("activityLog");

    let entry = document.createElement("p");

    entry.textContent =
        new Date().toLocaleString() +
        " - Administrator: " + message;

    if (log.innerText === "No activities recorded yet.") {
        log.innerHTML = "";
    }

    log.prepend(entry);
}

// Permission Checking

function checkPermission(role, feature) {

    return permissions[role]?.includes(feature) || false;
}

// Example

console.log(
    "Sales Staff can access Inventory:",
    checkPermission("Sales Staff", "Inventory")
);

// Initial Display

displayStaff();