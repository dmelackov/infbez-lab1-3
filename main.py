import sys
import os
import json
import hashlib
from PySide6 import QtWidgets, QtGui
from encrypter import rc4_encrypt_decrypt_file

class UserManager:
    def __init__(self, filename='users.enc'):
        self.filename = filename
        self.users = {}
        self.phrase = ''

    def load(self, phrase: str) -> bool:
        self.phrase = phrase
        if not os.path.exists(self.filename):
            self.users = {'Admin': {'hash': hashlib.sha256(b'').hexdigest(), 'blocked': False, 'restrictions': False, 'need_change': False}}
            self.save()
            return True
        with open(self.filename, 'rb') as f:
            cipher_text = f.read()
        if not cipher_text:
            return False
        try:
            plain = rc4_encrypt_decrypt_file(self.phrase, cipher_text, encrypt=False)
            self.users = json.loads(plain.decode())
            if 'Admin' not in self.users:
                return False
            return True
        except:
            return False


    def save(self):
        data = json.dumps(self.users).encode()
        # print("Шифруем: " + json.dumps(self.users))
        cipher_text = rc4_encrypt_decrypt_file(self.phrase, data, encrypt=True)
        with open(self.filename, 'wb') as f:
            f.write(cipher_text)

class UsersManagementWindow(QtWidgets.QDialog):
    def __init__(self, user_manager, parent=None):
        super().__init__(parent)
        self.user_manager = user_manager
        self.setWindowTitle("Просмотр пользователей")
        self.layout = QtWidgets.QVBoxLayout()

        self.table = QtWidgets.QTableWidget()
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(["Пользователь", "Заблокирован", "Ограничения"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.refresh_table()
        self.layout.addWidget(self.table)

        btn_layout = QtWidgets.QHBoxLayout()
        add_btn = QtWidgets.QPushButton("Добавить пользователя")
        add_btn.clicked.connect(self.add_user)
        btn_layout.addWidget(add_btn)

        block_btn = QtWidgets.QPushButton("Блокировать/Разблокировать")
        block_btn.clicked.connect(self.block_user)
        btn_layout.addWidget(block_btn)

        toggle_btn = QtWidgets.QPushButton("Переключить ограничения")
        toggle_btn.clicked.connect(self.toggle_restrictions)
        btn_layout.addWidget(toggle_btn)

        close_btn = QtWidgets.QPushButton("Закрыть")
        close_btn.clicked.connect(self.close)
        btn_layout.addWidget(close_btn)

        self.layout.addLayout(btn_layout)
        self.setLayout(self.layout)

    def refresh_table(self):
        self.table.setRowCount(0)
        for user, data in self.user_manager.users.items():
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QtWidgets.QTableWidgetItem(user))
            self.table.setItem(row, 1, QtWidgets.QTableWidgetItem("Да" if data['blocked'] else "Нет"))
            self.table.setItem(row, 2, QtWidgets.QTableWidgetItem("Да" if data['restrictions'] else "Нет"))

    def add_user(self):
        name, ok = QtWidgets.QInputDialog.getText(self, "Добавить пользователя", "Введите имя нового пользователя:")
        if not ok or not name:
            return
        if name in self.user_manager.users:
            QtWidgets.QMessageBox.warning(self, "Ошибка", "Пользователь уже существует")
            return
        self.user_manager.users[name] = {'hash': hashlib.sha256(b'').hexdigest(), 'blocked': False, 'restrictions': False, 'need_change': False}
        QtWidgets.QMessageBox.information(self, "Успех", "Пользователь добавлен")
        self.refresh_table()

    def block_user(self):
        selected = self.table.selectedItems()
        if not selected:
            QtWidgets.QMessageBox.warning(self, "Ошибка", "Выберите пользователя")
            return
        user = selected[0].text()
        self.user_manager.users[user]['blocked'] = not self.user_manager.users[user]['blocked']
        status = "заблокирован" if self.user_manager.users[user]['blocked'] else "разблокирован"
        QtWidgets.QMessageBox.information(self, "Успех", f"Пользователь {user} {status}")
        self.refresh_table()

    def toggle_restrictions(self):
        selected = self.table.selectedItems()
        if not selected:
            QtWidgets.QMessageBox.warning(self, "Ошибка", "Выберите пользователя")
            return
        user = selected[0].text()
        if not self.user_manager.users[user]['restrictions']:
            self.user_manager.users[user]['need_change'] = True
        self.user_manager.users[user]['restrictions'] = not self.user_manager.users[user]['restrictions']
        status = "включены" if self.user_manager.users[user]['restrictions'] else "отключены"
        QtWidgets.QMessageBox.information(self, "Успех", f"Ограничения для {user} {status}")
        self.refresh_table()

class MainWindow(QtWidgets.QMainWindow):
    def __init__(self, user_manager, current_user, is_admin):
        super().__init__()
        self.setFixedWidth(500)  # Установка фиксированной ширины окна в 500 пикселей
        self.user_manager = user_manager
        self.current_user = current_user
        self.is_admin = is_admin
        self.setWindowTitle("Система управления пользователями")
        self.statusBar().showMessage(f"Вошел как {current_user}")

        menubar = self.menuBar()
        file_menu = menubar.addMenu("Файл")
        exit_action = QtGui.QAction("Выход", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        if is_admin:
            admin_menu = menubar.addMenu("Админ")
            change_pw_action = QtGui.QAction("Сменить пароль", self)
            change_pw_action.triggered.connect(self.change_password)
            admin_menu.addAction(change_pw_action)

            view_users_action = QtGui.QAction("Просмотр пользователей", self)
            view_users_action.triggered.connect(self.view_users)
            admin_menu.addAction(view_users_action)

        else:
            user_menu = menubar.addMenu("Пользователь")
            change_pw_action = QtGui.QAction("Сменить пароль", self)
            change_pw_action.triggered.connect(self.change_password)
            user_menu.addAction(change_pw_action)

        help_menu = menubar.addMenu("Справка")
        about_action = QtGui.QAction("О программе", self)
        about_action.triggered.connect(self.about)
        help_menu.addAction(about_action)

        # Central widget with buttons
        central_widget = QtWidgets.QWidget()
        self.setCentralWidget(central_widget)
        layout = QtWidgets.QVBoxLayout()
        central_widget.setLayout(layout)

        if is_admin:
            change_pw_btn = QtWidgets.QPushButton("Сменить пароль")
            change_pw_btn.clicked.connect(self.change_password)
            layout.addWidget(change_pw_btn)

            view_users_btn = QtWidgets.QPushButton("Просмотр пользователей")
            view_users_btn.clicked.connect(self.view_users)
            layout.addWidget(view_users_btn)

        else:
            change_pw_btn = QtWidgets.QPushButton("Сменить пароль")
            change_pw_btn.clicked.connect(self.change_password)
            layout.addWidget(change_pw_btn)

        exit_btn = QtWidgets.QPushButton("Выход")
        exit_btn.clicked.connect(self.close)
        layout.addWidget(exit_btn)

        layout.addStretch()

    def closeEvent(self, event):
        self.user_manager.save()
        event.accept()

    def change_password(self, init: bool=False):
        old_pw, ok = QtWidgets.QInputDialog.getText(self, "Старый пароль", "Введите старый пароль:", QtWidgets.QLineEdit.Password)
        if not ok:
            return
        user_data = self.user_manager.users[self.current_user]
        if hashlib.sha256(old_pw.encode()).hexdigest() != user_data['hash']:
            QtWidgets.QMessageBox.warning(self, "Ошибка", "Неверный старый пароль")
            return
        while True:
            new_pw, ok = QtWidgets.QInputDialog.getText(self, "Новый пароль", "Введите новый пароль:", QtWidgets.QLineEdit.Password)
            if not ok:
                return
            confirm_pw, ok = QtWidgets.QInputDialog.getText(self, "Подтверждение пароля", "Подтвердите новый пароль:", QtWidgets.QLineEdit.Password)
            if not ok:
                return
            if new_pw != confirm_pw:
                QtWidgets.QMessageBox.warning(self, "Ошибка", "Пароли не совпадают")
                continue
            if user_data['restrictions']:
                if not (any(c.islower() for c in new_pw) and any(c.isupper() for c in new_pw) and any(c.isdigit() for c in new_pw)):
                    reply = QtWidgets.QMessageBox.question(self, "Ограничения", "Пароль должен содержать строчные, прописные буквы и цифры.\nПопробовать снова?", QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No)
                    if reply == QtWidgets.QMessageBox.No:
                        return
                    continue
            user_data['hash'] = hashlib.sha256(new_pw.encode()).hexdigest()
            user_data['need_change'] = False
            QtWidgets.QMessageBox.information(self, "Успех", "Пароль изменен")
            break
    def set_password(self):
        old_pw, ok = QtWidgets.QInputDialog.getText(self, "Старый пароль", "Введите старый пароль:", QtWidgets.QLineEdit.Password)
        if not ok:
            return
        user_data = self.user_manager.users[self.current_user]
        if hashlib.sha256(old_pw.encode()).hexdigest() != user_data['hash']:
            QtWidgets.QMessageBox.warning(self, "Ошибка", "Неверный старый пароль")
            return
        user_data = self.user_manager.users[self.current_user]
        while True:
            new_pw, ok = QtWidgets.QInputDialog.getText(self, "Новый пароль", "Введите новый пароль:", QtWidgets.QLineEdit.Password)
            if not ok:
                sys.exit(0)
            confirm_pw, ok = QtWidgets.QInputDialog.getText(self, "Подтверждение пароля", "Подтвердите новый пароль:", QtWidgets.QLineEdit.Password)
            if not ok:
                sys.exit(0)
            if new_pw != confirm_pw:
                QtWidgets.QMessageBox.warning(self, "Ошибка", "Пароли не совпадают")
                continue
            if user_data['restrictions']:
                if not (any(c.islower() for c in new_pw) and any(c.isupper() for c in new_pw) and any(c.isdigit() for c in new_pw)):
                    QtWidgets.QMessageBox.warning(self, "Ограничения", "Пароль должен содержать строчные, прописные буквы и цифры.")
                    continue
            user_data['hash'] = hashlib.sha256(new_pw.encode()).hexdigest()
            user_data['need_change'] = False
            QtWidgets.QMessageBox.information(self, "Успех", "Пароль изменен")
            self.user_manager.save()
            break
    def view_users(self):
        if not self.is_admin:
            return
        dialog = UsersManagementWindow(self.user_manager, self)
        dialog.exec()

    def about(self):
        QtWidgets.QMessageBox.about(self, "О программе", "Автор: Елацков Дмитрий\nНомер задания: 12")

def main():
    app = QtWidgets.QApplication(sys.argv)
    user_manager = UserManager()

    # Master phrase dialog
    while True:
        phrase, ok = QtWidgets.QInputDialog.getText(
            None, "Парольная фраза", "Введите парольную фразу:",
            QtWidgets.QLineEdit.Password
        )
        if not ok:
            sys.exit(0)
        if user_manager.load(phrase):
            break
        QtWidgets.QMessageBox.warning(None, "Ошибка", "Неверная парольная фраза или недействительный файл")

    def login_dialog():
        dialog = QtWidgets.QDialog()
        dialog.setWindowTitle("Вход")
        layout = QtWidgets.QVBoxLayout()

        name_label = QtWidgets.QLabel("Имя пользователя:")
        name_input = QtWidgets.QLineEdit()
        pw_label = QtWidgets.QLabel("Пароль:")
        pw_input = QtWidgets.QLineEdit()
        pw_input.setEchoMode(QtWidgets.QLineEdit.Password)

        login_btn = QtWidgets.QPushButton("Войти")
        cancel_btn = QtWidgets.QPushButton("Отмена")

        btn_layout = QtWidgets.QHBoxLayout()
        btn_layout.addWidget(login_btn)
        btn_layout.addWidget(cancel_btn)

        layout.addWidget(name_label)
        layout.addWidget(name_input)
        layout.addWidget(pw_label)
        layout.addWidget(pw_input)
        layout.addLayout(btn_layout)
        dialog.setLayout(layout)

        attempts = 3
        current_user = None
        is_admin = False

        def try_login():
            nonlocal attempts, current_user, is_admin
            name = name_input.text()
            pw = pw_input.text()
            if name not in user_manager.users:
                QtWidgets.QMessageBox.warning(dialog, "Ошибка", "Пользователь не найден. Попробуйте снова или отмените.")
                return
            user_data = user_manager.users[name]
            if user_data['blocked']:
                QtWidgets.QMessageBox.warning(dialog, "Ошибка", "Пользователь заблокирован.")
                return
            if hashlib.sha256(pw.encode()).hexdigest() != user_data['hash']:
                attempts -= 1
                if attempts > 0:
                    QtWidgets.QMessageBox.warning(dialog, "Ошибка", f"Неверный пароль. Осталось попыток: {attempts}.")
                else:
                    QtWidgets.QMessageBox.critical(dialog, "Ошибка", "Слишком много попыток. Выход.")
                    sys.exit(0)
                return
            # Успешный вход
            current_user = name
            is_admin = name == 'Admin'
            if user_data['hash'] == hashlib.sha256(b'').hexdigest() or user_data['need_change']:
                dialog.hide()
                if user_data['need_change']:
                    QtWidgets.QMessageBox.warning(None, "Ограничения", "Администратор наложил ограничения, необходимо изменить пароль.")
                main_win = MainWindow(user_manager, current_user, is_admin)
                main_win.set_password()
                if user_data['hash'] == hashlib.sha256(b'').hexdigest():
                    QtWidgets.QMessageBox.warning(None, "Ошибка", "Вы должны установить пароль.")
                    sys.exit(0)()
            else:
                dialog.accept()
                dialog.done(QtWidgets.QDialog.Accepted)

        login_btn.clicked.connect(try_login)
        cancel_btn.clicked.connect(sys.exit)

        if dialog.exec() == QtWidgets.QDialog.Accepted:
            return current_user, is_admin
        else:
            return None, False

    while True:
        current_user, is_admin = login_dialog()
        if not current_user:
            continue
        main_win = MainWindow(user_manager, current_user, is_admin)
        main_win.show()
        app.exec()  # ждём, пока закроется главное окно

if __name__ == "__main__":
    main()