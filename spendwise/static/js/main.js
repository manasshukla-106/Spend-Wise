// Main UI Functions
const modalBox = document.querySelector('.modal-box');
const addTxModal = document.getElementById('addTransactionModal');
const editTxModal = document.getElementById('editTransactionModal');
const deleteTxModal = document.getElementById('deleteTxModal');
const addCatModal = document.getElementById('addCategoryModal');
const editCatModal = document.getElementById('editCategoryModal');
const deleteCatModal = document.getElementById('deleteCategoryModal');

// Reset Data
async function resetData() {
    const confirmation = confirm('⚠️ WARNING: This action will permanently erase ALL your transactions, budgets, and categories. Are you absolutely sure you want to proceed?');
    if (confirmation) {
        try {
            const response = await fetch('/api/seed-reset', { method: 'POST' });
            const result = await response.json();
            if (result.success) {
                alert('Data has been reset successfully.');
                window.location.reload();
            } else {
                alert('Error: ' + result.message);
            }
        } catch (error) {
            alert('An error occurred while resetting data: ' + error);
        }
    }
}

// Sidebar Collapse Toggle
const toggleBtn = document.getElementById('toggleSidebar');
const sidebar = document.getElementById('sidebar');

if (toggleBtn && sidebar) {
    toggleBtn.addEventListener('click', () => {
        sidebar.classList.toggle('collapsed');
        
        // Save state in localStorage
        const isCollapsed = sidebar.classList.contains('collapsed');
        localStorage.setItem('sidebar_collapsed', isCollapsed);
    });

    // Restore state on load (IMMEDIATELY)
    if (localStorage.getItem('sidebar_collapsed') === 'true') {
        sidebar.classList.add('collapsed');
    }
}

// Open/Close Modals
function openAddTransactionModal() { 
    const modal = document.getElementById('addTransactionModal');
    const box = modal.querySelector('.modal-box');
    modal.classList.replace('hidden', 'flex'); 
    setTimeout(() => box.classList.remove('scale-95', 'opacity-0'), 10); 
}
function closeAddTransactionModal() { 
    const modal = document.getElementById('addTransactionModal');
    const box = modal.querySelector('.modal-box');
    box.classList.add('scale-95', 'opacity-0'); 
    setTimeout(() => modal.classList.replace('flex', 'hidden'), 200); 
}

function openEditModal(id, title, amount, type, catId, date, notes) {
    document.getElementById('editForm').action = `/transactions/edit/${id}`;
    document.getElementById('edit_title').value = title;
    document.getElementById('edit_amount').value = amount;
    document.getElementById('edit_type').value = type;
    document.getElementById('edit_cat_select').value = catId;
    document.getElementById('edit_date').value = date;
    document.getElementById('edit_notes').value = notes;
    filterCategoryDropdown(type, 'edit_cat_select');
    editTxModal.classList.replace('hidden', 'flex');
}
function closeEditModal() { editTxModal.classList.replace('flex', 'hidden'); }

function confirmDeleteTx(id, title, amount) {
    document.getElementById('deleteForm').action = `/transactions/delete/${id}`;
    document.getElementById('del_tx_title').textContent = title;
    document.getElementById('del_tx_amount').textContent = amount;
    deleteTxModal.classList.replace('hidden', 'flex');
}
function closeDeleteModal() { deleteTxModal.classList.replace('flex', 'hidden'); }

// Category Modals
function openAddCategoryModal() { addCatModal.classList.replace('hidden', 'flex'); }
function closeAddCategoryModal() { addCatModal.classList.replace('flex', 'hidden'); }

function openEditCategoryModal(id, name, type, color, icon, budget) {
    document.getElementById('editCategoryForm').action = `/categories/edit/${id}`;
    document.getElementById('edit_cat_name').value = name;
    document.getElementById('edit_cat_type').value = type;
    document.getElementById('edit_cat_color').value = color;
    document.getElementById('edit_cat_icon').value = icon;
    document.getElementById('edit_cat_budget').value = budget;
    editCatModal.classList.replace('hidden', 'flex');
}
function closeEditCategoryModal() { editCatModal.classList.replace('flex', 'hidden'); }

function confirmDeleteCategory(id, name) {
    document.getElementById('deleteCatForm').action = `/categories/delete/${id}`;
    document.getElementById('del_cat_name').textContent = name;
    deleteCatModal.classList.replace('hidden', 'flex');
}
function closeDeleteCatModal() { deleteCatModal.classList.replace('flex', 'hidden'); }

// Helper: Filter Categories based on Type (Expense vs Income)
function filterCategoryDropdown(type, selectId) {
    const select = document.getElementById(selectId);
    const options = select.querySelectorAll('option');
    options.forEach(opt => {
        if (opt.dataset.type === type) {
            opt.style.display = 'block';
        } else {
            opt.style.display = 'none';
        }
    });
    // Select first visible
    for (let opt of options) {
        if (opt.style.display === 'block') {
            select.value = opt.value;
            break;
        }
    }
}

// Sidebar Mobile Toggle
document.getElementById('mobileMenuBtn').addEventListener('click', () => {
    document.getElementById('sidebar').classList.toggle('-translate-x-full');
});
