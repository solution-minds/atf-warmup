// Buttons start hidden, so they only appear when JavaScript can make them work.
document.querySelectorAll("[data-show-password]").forEach((toggleButton) => {
  const passwordInput = document.getElementById(toggleButton.dataset.showPassword);
  const fieldName = toggleButton.getAttribute("aria-label").replace("Show ", "");
  toggleButton.hidden = false;

  toggleButton.addEventListener("click", () => {
    const shouldShow = passwordInput.type === "password";
    passwordInput.type = shouldShow ? "text" : "password";
    toggleButton.textContent = shouldShow ? "Hide" : "Show";
    toggleButton.setAttribute("aria-pressed", String(shouldShow));
    toggleButton.setAttribute("aria-label", `${shouldShow ? "Hide" : "Show"} ${fieldName}`);
  });
});
