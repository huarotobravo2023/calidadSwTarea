
function showLoading() {
    document.querySelector('.loading').classList.add('active');
}

function hideLoading() {
    document.querySelector('.loading').classList.remove('active');
}

function filterNotes(category) {
    const notes = document.querySelectorAll('.note');
    notes.forEach(note => {
        if (!category || note.dataset.category === category) {
            note.style.display = 'block';
        } else {
            note.style.display = 'none';
        }
    });
}


function validateForm() {
    const title = document.getElementById('title').value.trim();
    const content = document.getElementById('content').value.trim();
    
    if (!title) {
        showError('El título es requerido');
        return false;
    }
    
    if (!content) {
        showError('El contenido es requerido');
        return false;
    }
    
    if (title.length > 100) {
        showError('El título no puede exceder los 100 caracteres');
        return false;
    }
    
    return true;
}

function showError(message) {
    const errorDiv = document.getElementById('error-message');
    errorDiv.textContent = message;
    errorDiv.style.display = 'block';
    setTimeout(() => {
        errorDiv.style.display = 'none';
    }, 3000);
}
