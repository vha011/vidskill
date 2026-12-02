import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import CloneVoicePage from "./components/CloneVoicePage";
import "./styles.css";

// Cửa sổ clone giọng (label `clone-voice`, mở bằng lệnh open_clone_window) nạp
// cùng frontend với tham số ?view=clone-voice và render trang Upload Giọng riêng
// thay vì giao diện chính.
const isCloneView = new URLSearchParams(window.location.search).get("view") === "clone-voice";

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>{isCloneView ? <CloneVoicePage /> : <App />}</React.StrictMode>,
);
