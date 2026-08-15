<img width="1920" height="1046" alt="Capture" src="https://github.com/user-attachments/assets/ac0e2642-eeac-41cf-b905-c2544c4a896a" />


# 🖥️ PyRevive Studio (Flask + PyWebView)

A lightweight, modern desktop application built using **Python (Flask)** for the backend and **HTML/CSS/JavaScript** for the frontend, packaged natively using **PyWebView** so it runs seamlessly as a standalone desktop app without needing a web browser window.

---

## ✨ Features

* **Native Desktop Window:** Runs in its own dedicated application window rather than a standard web browser tab.
* **Flask Backend:** Powerful Python backend for handling API requests and server-side logic.
* **Interactive Frontend:** Clean, responsive user interface built with HTML5, CSS3, and JavaScript (`fetch` API).
* **Easy to Package & Compile:** Can be packaged into a single standalone `.exe` executable file using PyInstaller or analyzed/inspected using tools like [Pylingual](https://pylingual.io/) if needed.

---

## 🛠️ Project Structure

```text
PyRevive-Studio/
│
├── app.py             # Backend server, PyWebView controller, and dynamic path handler
├── index.html         # Frontend UI (located in the root directory)
└── README.md          # Project documentation

```

---

## ⚙️ Installation & Setup

1. **Clone the repository:**
```bash
git clone [https://github.com/Jayasankha-dev/PyRevive-Studio.git](https://github.com/Jayasankha-dev/PyRevive-Studio.git) && cd PyRevive-Studio

```


2. **Install the required dependencies:**
```bash
pip install flask pywebview pyinstaller

```


3. **Run the application locally:**
```bash
python app.py

```



---

## 📦 Building into a Standalone `.exe`

To package the application into a single executable file for Windows including your `index.html`, run the following command in your terminal:

```bash
pyinstaller --onefile --noconsole --add-data "index.html;." app.py

```

Once the build process completes successfully, you will find your standalone `app.exe` file inside the `dist` folder.

---

## 📄 License

This project is open-source and available under the [MIT License](https://github.com/Jayasankha-dev/PyRevive-Studio/tree/main?tab=MIT-1-ov-file)
