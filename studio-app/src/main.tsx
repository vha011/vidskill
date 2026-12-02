import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import "./styles.css";

// Lỗi nạp/render sớm thì hiện chữ lên màn hình thay vì treo trang trắng.
window.addEventListener("error", (e) => {
  const root = document.getElementById("root");
  if (root && !root.hasChildNodes()) {
    root.textContent = `Lỗi nạp trang: ${e.message}`;
  }
});

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
