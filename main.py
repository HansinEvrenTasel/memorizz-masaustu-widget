import sys
from PyQt5.QtWidgets import QApplication
from ui.main_window import HediyeWidget # Tasarım dosyamızı içeri aktardık

if __name__ == '__main__':
    app = QApplication(sys.argv)
    widget = HediyeWidget()
    widget.show()
    sys.exit(app.exec_())