// "[ copy link ]" on the downloads page: puts a release's URL on the clipboard, which Mochy's
// Add a module screen accepts. The button says so for a moment, so the copy is visible.
document.querySelectorAll("button.copy").forEach((button) => {
  const label = button.textContent;
  button.addEventListener("click", async () => {
    await navigator.clipboard.writeText(button.dataset.copy);
    button.textContent = "[ copied ]";
    setTimeout(() => { button.textContent = label; }, 1500);
  });
});
