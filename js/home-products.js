async function loadHomeProducts() {
    const container = document.getElementById("home-products");

    if (!container) return;

    container.textContent = "در حال دریافت محصولات...";

    try {
        const products = await getProducts();

        container.replaceChildren();

        if (products.length === 0) {
            container.textContent = "فعلاً محصولی موجود نیست.";
            return;
        }

        for (const product of products.slice(0, 4)) {
            const card = document.createElement("article");
            card.className = "product-card";

            const primaryImage = product.images.find(
                image => image.is_primary
            ) || product.images[0];

            if (primaryImage) {
                const image = document.createElement("img");
                image.src = getImageUrl(primaryImage.image);
                image.alt = primaryImage.alt_text || product.name;
                card.appendChild(image);
            }

            const name = document.createElement("h3");
            name.textContent = product.name;

            const price = document.createElement("p");
            price.textContent =
                Number(product.price).toLocaleString("fa-IR")
                + " تومان";

            card.append(name, price);
            container.appendChild(card);
        }

    } catch (error) {
        console.error(error);
        container.textContent = "خطا در دریافت محصولات.";
    }
}

document.addEventListener("DOMContentLoaded", loadHomeProducts);