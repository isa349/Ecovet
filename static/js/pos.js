// ============================================================
//  Punto de Venta - ticket, codigo de barras y cobro (JSON API)
// ============================================================
(function () {
  const cart = []; // {id, nombre, precio, costo, stock, cant}

  const ticketBody = document.getElementById("ticket-body");
  const ticketTotal = document.getElementById("ticket-total");
  const cobrarBtn = document.getElementById("cobrar-btn");
  const barcodeInput = document.getElementById("barcode-input");
  const prodFilter = document.getElementById("prod-filter");
  const pagoRecibe = document.getElementById("pago-recibe");
  const pagoCambio = document.getElementById("pago-cambio");
  const descuentoInput = document.getElementById("venta-descuento");

  function money(n) {
    return "$" + Number(n).toFixed(2);
  }

  function total() {
    const sub = cart.reduce((a, c) => a + c.precio * c.cant, 0);
    const desc = parseFloat(descuentoInput.value) || 0;
    return Math.max(0, sub - desc);
  }

  function render() {
    ticketBody.innerHTML = "";
    if (cart.length === 0) {
      ticketBody.innerHTML = '<tr class="empty-row"><td colspan="4">Sin productos</td></tr>';
    }
    cart.forEach((item, i) => {
      const sub = item.precio * item.cant;
      const tr = document.createElement("tr");
      tr.innerHTML =
        "<td>" + item.nombre + "</td>" +
        '<td><input type="number" min="1" max="' + item.stock + '" value="' + item.cant + '" data-i="' + i + '" class="qty"></td>' +
        "<td>" + money(sub) + "</td>" +
        '<td><button type="button" class="link-danger" data-del="' + i + '">x</button></td>';
      ticketBody.appendChild(tr);
    });
    ticketTotal.textContent = money(total());
    cobrarBtn.disabled = cart.length === 0;
    updateCambio();
  }

  function updateCambio() {
    const recibe = parseFloat(pagoRecibe.value) || 0;
    pagoCambio.textContent = money(Math.max(0, recibe - total()));
  }

  function addProduct(p) {
    if (p.stock <= 0) {
      window.showToast && window.showToast("Sin stock: " + p.nombre, "error");
      return;
    }
    const existing = cart.find((c) => c.id === p.id);
    if (existing) {
      if (existing.cant < p.stock) existing.cant++;
    } else {
      cart.push({ id: p.id, nombre: p.nombre, precio: p.precio, costo: p.costo, stock: p.stock, cant: 1 });
    }
    render();
  }

  function productFromBtn(btn) {
    return {
      id: parseInt(btn.dataset.id),
      nombre: btn.dataset.nombre,
      precio: parseFloat(btn.dataset.precio),
      costo: parseFloat(btn.dataset.costo) || 0,
      stock: parseInt(btn.dataset.stock),
    };
  }

  document.getElementById("pos-products").addEventListener("click", (e) => {
    const btn = e.target.closest(".pos-prod");
    if (btn) addProduct(productFromBtn(btn));
  });

  ticketBody.addEventListener("input", (e) => {
    if (e.target.classList.contains("qty")) {
      const i = parseInt(e.target.dataset.i);
      let v = parseInt(e.target.value) || 1;
      if (v < 1) v = 1;
      if (v > cart[i].stock) v = cart[i].stock;
      cart[i].cant = v;
      render();
    }
  });
  ticketBody.addEventListener("click", (e) => {
    if (e.target.dataset.del !== undefined) {
      cart.splice(parseInt(e.target.dataset.del), 1);
      render();
    }
  });

  // Codigo de barras (lector fisico o tecleado) -> Enter
  barcodeInput.addEventListener("keydown", async (e) => {
    if (e.key !== "Enter" || e.nativeEvent?.isComposing) return;
    e.preventDefault();
    const code = barcodeInput.value.trim();
    if (!code) return;
    // 1) intento local
    const btn = document.querySelector('.pos-prod[data-barcode="' + code + '"]');
    if (btn) {
      addProduct(productFromBtn(btn));
    } else {
      // 2) consulta al servidor
      try {
        const r = await fetch("/api/producto?codigo=" + encodeURIComponent(code));
        const j = await r.json();
        if (j.ok) {
          const p = j.producto;
          addProduct({ id: p.id, nombre: p.nombre, precio: parseFloat(p.precio_venta), costo: parseFloat(p.precio_compra) || 0, stock: p.stock });
        } else {
          window.showToast && window.showToast("Codigo no encontrado: " + code, "error");
        }
      } catch (err) {
        window.showToast && window.showToast("Error al buscar el codigo", "error");
      }
    }
    barcodeInput.value = "";
  });

  prodFilter.addEventListener("input", () => {
    const q = prodFilter.value.toLowerCase();
    document.querySelectorAll(".pos-prod").forEach((b) => {
      b.style.display = b.dataset.nombre.toLowerCase().includes(q) ? "" : "none";
    });
  });

  pagoRecibe.addEventListener("input", updateCambio);
  descuentoInput.addEventListener("input", render);

  // Cobrar -> POST JSON
  cobrarBtn.addEventListener("click", async () => {
    if (cart.length === 0) return;
    cobrarBtn.disabled = true;
    const payload = {
      items: cart.map((c) => ({ id: c.id, nombre: c.nombre, precio: c.precio, costo: c.costo, cantidad: c.cant })),
      tipo: document.getElementById("venta-tipo").value,
      metodo: document.getElementById("venta-metodo").value,
      cliente: document.getElementById("venta-cliente").value.trim() || "Publico general",
      descuento: parseFloat(descuentoInput.value) || 0,
    };
    try {
      const r = await fetch("/pos/cobrar", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const j = await r.json();
      if (j.ok) {
        window.open("/ticket/" + j.venta_id, "_blank");
        window.location.reload();
      } else {
        window.showToast && window.showToast(j.error || "Error al cobrar", "error");
        cobrarBtn.disabled = false;
      }
    } catch (err) {
      window.showToast && window.showToast("Error de conexion", "error");
      cobrarBtn.disabled = false;
    }
  });

  // Escaner con camara (html5-qrcode)
  const scanBtn = document.getElementById("scan-btn");
  const scannerBox = document.getElementById("scanner-box");
  let scanner = null;
  scanBtn.addEventListener("click", () => {
    if (scanner) {
      scanner.stop().then(() => {
        scanner = null;
        scannerBox.classList.add("hidden");
        scanBtn.textContent = "Escanear con camara";
      });
      return;
    }
    scannerBox.classList.remove("hidden");
    scanBtn.textContent = "Detener camara";
    scanner = new Html5Qrcode("reader");
    scanner
      .start(
        { facingMode: "environment" },
        { fps: 10, qrbox: { width: 250, height: 150 } },
        (decodedText) => {
          barcodeInput.value = decodedText;
          barcodeInput.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter" }));
        },
        () => {}
      )
      .catch(() => {
        window.showToast && window.showToast("No se pudo abrir la camara", "error");
        scannerBox.classList.add("hidden");
        scanBtn.textContent = "Escanear con camara";
        scanner = null;
      });
  });

  render();
})();
