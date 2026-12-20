// "Show password" lives in a file, not inline, because the security policy blocks inline scripts.
const box = document.querySelector("#show-password");
box?.addEventListener("change", () => {
  document.querySelector("#password").type = box.checked ? "text" : "password";
});
