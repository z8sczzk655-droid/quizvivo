// Modo solo: cuenta regresiva y envío de la respuesta al servidor.
// El reloj de aquí solo es visual: el tiempo real lo mide el servidor.
(function () {
  const juego = document.getElementById("juego");
  const url = juego.dataset.url;
  const totalMs = Number(juego.dataset.segundos) * 1000;
  const fin = Date.now() + Number(juego.dataset.restante);
  const barra = document.getElementById("barra");
  const textoSeg = document.getElementById("segundos");
  const botones = document.querySelectorAll(".opcion");
  let enviado = false;

  function tic() {
    const restante = Math.max(0, fin - Date.now());
    barra.style.width = (restante / totalMs) * 100 + "%";
    textoSeg.textContent = Math.ceil(restante / 1000);
    if (restante <= 0) { enviar(null, null); return; }
    if (!enviado) requestAnimationFrame(tic);
  }

  async function enviar(opcionId, boton) {
    if (enviado) return;
    enviado = true;
    botones.forEach((b) => (b.disabled = true));
    if (boton) boton.classList.add("elegida");
    try {
      const r = await fetch(url, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ opcion_id: opcionId }),
      });
      const datos = await r.json();
      if (!r.ok) { location.reload(); return; }
      mostrar(datos, opcionId);
    } catch (e) {
      document.getElementById("veredicto").textContent = "Sin conexión. Recarga la página.";
      document.getElementById("resultado").hidden = false;
    }
  }

  function mostrar(datos, opcionId) {
    botones.forEach((b) => {
      const id = Number(b.dataset.id);
      if (id === datos.opcion_correcta_id) b.classList.add("correcta");
      else b.classList.add("apagada");
    });
    const v = document.getElementById("veredicto");
    if (datos.correcta) {
      v.textContent = "¡Correcto! +" + datos.puntos_ganados;
      v.className = "veredicto bien";
    } else {
      v.textContent = opcionId === null ? "¡Se acabó el tiempo!" : "Incorrecto";
      v.className = "veredicto mal";
    }
    document.getElementById("explicacion").textContent = datos.explicacion;
    const sig = document.getElementById("siguiente");
    sig.href = datos.siguiente_url;
    sig.textContent = datos.terminado ? "Ver resultados" : "Siguiente";
    document.querySelector(".puntos").textContent = datos.puntos_total + " pts";
    document.getElementById("resultado").hidden = false;
    sig.focus();
  }

  botones.forEach((b) => b.addEventListener("click", () => enviar(Number(b.dataset.id), b)));
  requestAnimationFrame(tic);
})();
