import sys, os, json
from datetime import datetime
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QTabWidget, QWidget, QVBoxLayout, QToolBar, QAction,
    QLineEdit, QFileDialog, QMessageBox, QListWidget, QDialog, QPushButton, QLabel,
    QInputDialog, QHBoxLayout
)
from PyQt5.QtWebEngineWidgets import QWebEngineView
from PyQt5.QtCore import QUrl, QStandardPaths

CONFIG_FILE = "browser_config.json"

# =====================================================
# ブラウザタブクラス
# =====================================================
class BrowserTab(QWidget):
    def __init__(self, parent=None, url="https://www.google.com"):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        self.browser = QWebEngineView()
        self.browser.setUrl(QUrl(url))
        layout.addWidget(self.browser)
        self.setLayout(layout)

# =====================================================
# メインブラウザウィンドウ
# =====================================================
class Browser(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Python Ultimate Browser")
        self.resize(1300, 850)
        self.dark_mode = False

        # --- 設定を読み込み ---
        self.config = self.load_config()
        self.bookmarks = self.config.get("bookmarks", [])
        self.history = self.config.get("history", [])
        self.home_page = self.config.get("home", "https://www.google.com")

        # URLバーを先に作成
        self.url_bar = QLineEdit()

        # --- タブ管理 ---
        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self.update_url_bar)
        self.setCentralWidget(self.tabs)

        # --- 最初のタブ ---
        self.add_new_tab(QUrl(self.home_page), "新しいタブ")

        # --- ツールバー ---
        toolbar = QToolBar()
        self.addToolBar(toolbar)

        back_btn = QAction("←", self)
        back_btn.triggered.connect(lambda: self.current_browser().back())
        toolbar.addAction(back_btn)

        forward_btn = QAction("→", self)
        forward_btn.triggered.connect(lambda: self.current_browser().forward())
        toolbar.addAction(forward_btn)

        reload_btn = QAction("🔄", self)
        reload_btn.triggered.connect(lambda: self.current_browser().reload())
        toolbar.addAction(reload_btn)

        home_btn = QAction("🏠", self)
        home_btn.triggered.connect(self.navigate_home)
        toolbar.addAction(home_btn)

        new_tab_btn = QAction("🆕", self)
        new_tab_btn.triggered.connect(lambda: self.add_new_tab())
        toolbar.addAction(new_tab_btn)

        self.url_bar.returnPressed.connect(self.navigate_to_url)
        toolbar.addWidget(self.url_bar)

        # --- ブックマーク ---
        bookmark_btn = QAction("⭐", self)
        bookmark_btn.triggered.connect(self.add_bookmark)
        toolbar.addAction(bookmark_btn)

        bookmarks_btn = QAction("📚", self)
        bookmarks_btn.triggered.connect(self.show_bookmark_manager)
        toolbar.addAction(bookmarks_btn)

        # --- 履歴機能 ---
        history_btn = QAction("🕘", self)
        history_btn.triggered.connect(self.show_history)
        toolbar.addAction(history_btn)

        # --- HTMLファイル開く ---
        open_file_btn = QAction("📂", self)
        open_file_btn.triggered.connect(self.open_html_file)
        toolbar.addAction(open_file_btn)

        # --- ダウンロード ---
        download_btn = QAction("⬇️", self)
        download_btn.triggered.connect(self.download_file)
        toolbar.addAction(download_btn)

        # --- スタートページ設定 ---
        home_set_btn = QAction("⚙️", self)
        home_set_btn.triggered.connect(self.set_home_page)
        toolbar.addAction(home_set_btn)

        # --- ダークモード切替 ---
        theme_btn = QAction("🌙", self)
        theme_btn.triggered.connect(self.toggle_theme)
        toolbar.addAction(theme_btn)

    # =====================================================
    # 基本機能
    # =====================================================
    def current_browser(self):
        current_tab = self.tabs.currentWidget()
        return current_tab.browser if current_tab else None

    def add_new_tab(self, qurl=None, label="新しいタブ"):
        if qurl is None:
            qurl = QUrl(self.home_page)
        browser_tab = BrowserTab(url=qurl.toString())
        i = self.tabs.addTab(browser_tab, label)
        self.tabs.setCurrentIndex(i)
        browser_tab.browser.urlChanged.connect(self.update_url_bar)
        browser_tab.browser.loadFinished.connect(self.update_tab_title)
        browser_tab.browser.urlChanged.connect(self.add_to_history)

    def close_tab(self, index):
        if self.tabs.count() > 1:
            self.tabs.removeTab(index)

    def navigate_home(self):
        self.current_browser().setUrl(QUrl(self.home_page))

    def navigate_to_url(self):
        url = self.url_bar.text()
        if not url.startswith("http"):
            url = "https://" + url
        self.current_browser().setUrl(QUrl(url))

    def update_url_bar(self):
        browser = self.current_browser()
        if browser:
            url = browser.url().toString()
            self.url_bar.setText(url)
            self.tabs.setTabText(self.tabs.currentIndex(), browser.page().title())

    def update_tab_title(self):
        browser = self.current_browser()
        if browser:
            index = self.tabs.indexOf(browser.parent())
            if index != -1:
                self.tabs.setTabText(index, browser.page().title())

    # =====================================================
    # 📚 ブックマーク機能
    # =====================================================
    def add_bookmark(self):
        url = self.current_browser().url().toString()
        if url not in self.bookmarks:
            self.bookmarks.append(url)
            QMessageBox.information(self, "ブックマーク追加", f"{url}\nをブックマークしました。")
            self.save_config()

    def show_bookmark_manager(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("ブックマーク編集")
        dlg.resize(500, 400)
        layout = QVBoxLayout(dlg)

        list_widget = QListWidget()
        list_widget.addItems(self.bookmarks)
        layout.addWidget(list_widget)

        delete_btn = QPushButton("削除")
        delete_btn.clicked.connect(lambda: self.delete_selected_bookmark(list_widget))
        layout.addWidget(delete_btn)

        open_btn = QPushButton("開く")
        open_btn.clicked.connect(lambda: self.open_selected_bookmark(list_widget))
        layout.addWidget(open_btn)

        dlg.exec_()

    def delete_selected_bookmark(self, list_widget):
        for item in list_widget.selectedItems():
            self.bookmarks.remove(item.text())
        list_widget.clear()
        list_widget.addItems(self.bookmarks)
        self.save_config()

    def open_selected_bookmark(self, list_widget):
        for item in list_widget.selectedItems():
            self.current_browser().setUrl(QUrl(item.text()))

    # =====================================================
    # 🕘 履歴機能
    # =====================================================
    def add_to_history(self):
        url = self.current_browser().url().toString()
        entry = f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} - {url}"
        if entry not in self.history:
            self.history.append(entry)
            self.save_config()

    def show_history(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("閲覧履歴")
        dlg.resize(600, 400)
        layout = QVBoxLayout(dlg)

        list_widget = QListWidget()
        list_widget.addItems(self.history)
        layout.addWidget(list_widget)

        open_btn = QPushButton("開く")
        open_btn.clicked.connect(lambda: self.open_history_item(list_widget))
        layout.addWidget(open_btn)

        clear_btn = QPushButton("履歴をクリア")
        clear_btn.clicked.connect(lambda: self.clear_history(list_widget))
        layout.addWidget(clear_btn)

        dlg.exec_()

    def open_history_item(self, list_widget):
        if list_widget.selectedItems():
            url = list_widget.selectedItems()[0].text().split(" - ", 1)[1]
            self.current_browser().setUrl(QUrl(url))

    def clear_history(self, list_widget):
        self.history.clear()
        list_widget.clear()
        self.save_config()

    # =====================================================
    # 📂 HTMLファイルを開く
    # =====================================================
    def open_html_file(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "HTMLファイルを開く", "", "HTML Files (*.html *.htm)")
        if file_path:
            self.current_browser().setUrl(QUrl.fromLocalFile(file_path))

    # =====================================================
    # ⬇️ ダウンロード機能
    # =====================================================
    def download_file(self):
        url, ok = QInputDialog.getText(self, "ファイルをダウンロード", "URLを入力:")
        if ok and url:
            save_path, _ = QFileDialog.getSaveFileName(self, "保存先を選択")
            if save_path:
                import urllib.request
                try:
                    urllib.request.urlretrieve(url, save_path)
                    QMessageBox.information(self, "完了", "ダウンロード完了！")
                except Exception as e:
                    QMessageBox.warning(self, "エラー", f"ダウンロード失敗: {e}")

    # =====================================================
    # ⚙️ スタートページ設定
    # =====================================================
    def set_home_page(self):
        url, ok = QInputDialog.getText(self, "スタートページ設定", "URLを入力:", text=self.home_page)
        if ok and url:
            self.home_page = url
            self.save_config()
            QMessageBox.information(self, "設定完了", f"スタートページを {url} に変更しました。")

    # =====================================================
    # 🌙 ダークモード
    # =====================================================
    def toggle_theme(self):
        if not self.dark_mode:
            self.setStyleSheet("""
                QMainWindow, QToolBar, QTabWidget, QLineEdit, QListWidget {
                    background-color: #222;
                    color: #eee;
                    border: none;
                }
                QToolBar QLineEdit {
                    background-color: #333;
                    color: #fff;
                }
            """)
            self.dark_mode = True
        else:
            self.setStyleSheet("")
            self.dark_mode = False

    # =====================================================
    # 設定保存／読み込み
    # =====================================================
    def save_config(self):
        data = {
            "bookmarks": self.bookmarks,
            "history": self.history,
            "home": self.home_page
        }
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def load_config(self):
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        return {}

# =====================================================
# メイン起動
# =====================================================
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("Python Ultimate Browser")
    window = Browser()
    window.show()
    sys.exit(app.exec_())
