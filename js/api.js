const API_BASE_URL = "http://127.0.0.1:8000";

async function getProducts() {
    const response = await fetch(
        `${API_BASE_URL}/api/v1/products/`
    );

    if (!response.ok) {
        throw new Error(`HTTP error: ${response.status}`);
    }

    return await response.json();
}

function getImageUrl(imagePath) {
    if (!imagePath) return "";

    return new URL(imagePath, API_BASE_URL).href;
}