import sys
import json
import time
import random
import threading
from datetime import datetime
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QLabel, QLineEdit, QPushButton, QTextEdit, QListWidget, 
    QListWidgetItem, QMessageBox, QFormLayout, QGroupBox, QSpinBox
)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
import requests

class CourseHunterApp(QMainWindow):
    update_signal = pyqtSignal(str)
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle('抢课工具')
        self.setGeometry(100, 100, 800, 600)
        self.course_list = []
        self.running = False
        self.thread = None
        self.update_signal.connect(self.update_log)
        self.init_ui()
        self.load_config()
    
    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        
        # 配置区域
        config_group = QGroupBox('配置')
        config_layout = QFormLayout()
        
        self.cookie_input = QLineEdit()
        self.cookie_input.setPlaceholderText('输入Cookie')
        config_layout.addRow('Cookie:', self.cookie_input)
        
        self.referer_input = QLineEdit()
        self.referer_input.setText('http://xk1.cqupt.edu.cn/xuanke.php')
        config_layout.addRow('Referer:', self.referer_input)
        
        self.url_input = QLineEdit()
        self.url_input.setText('http://xk1.cqupt.edu.cn/xkPost.php')
        config_layout.addRow('接口地址:', self.url_input)
        
        self.interval_input = QSpinBox()
        self.interval_input.setRange(1, 10)
        self.interval_input.setValue(3)
        config_layout.addRow('请求间隔(秒):', self.interval_input)
        
        config_group.setLayout(config_layout)
        main_layout.addWidget(config_group)
        
        # 课程管理区域
        course_group = QGroupBox('课程管理')
        course_layout = QVBoxLayout()
        
        course_form = QFormLayout()
        self.jxb_input = QLineEdit()
        self.jxb_input.setPlaceholderText('教学班号')
        course_form.addRow('教学班号:', self.jxb_input)
        
        self.kcbh_input = QLineEdit()
        self.kcbh_input.setPlaceholderText('课程编号')
        course_form.addRow('课程编号:', self.kcbh_input)
        
        self.kclb_input = QLineEdit()
        self.kclb_input.setText('选修')
        course_form.addRow('课程类别:', self.kclb_input)
        
        self.kch_type_input = QLineEdit()
        self.kch_type_input.setText('全校选修')
        course_form.addRow('课程类型:', self.kch_type_input)
        
        course_layout.addLayout(course_form)
        
        course_buttons = QHBoxLayout()
        self.add_course_btn = QPushButton('添加课程')
        self.add_course_btn.clicked.connect(self.add_course)
        course_buttons.addWidget(self.add_course_btn)
        
        self.clear_course_btn = QPushButton('清空课程')
        self.clear_course_btn.clicked.connect(self.clear_courses)
        course_buttons.addWidget(self.clear_course_btn)
        
        course_layout.addLayout(course_buttons)
        
        self.course_list_widget = QListWidget()
        course_layout.addWidget(self.course_list_widget)
        
        course_group.setLayout(course_layout)
        main_layout.addWidget(course_group)
        
        # 控制区域
        control_layout = QHBoxLayout()
        self.start_btn = QPushButton('开始抢课')
        self.start_btn.clicked.connect(self.start_hunting)
        control_layout.addWidget(self.start_btn)
        
        self.stop_btn = QPushButton('停止抢课')
        self.stop_btn.clicked.connect(self.stop_hunting)
        self.stop_btn.setEnabled(False)
        control_layout.addWidget(self.stop_btn)
        
        self.save_config_btn = QPushButton('保存配置')
        self.save_config_btn.clicked.connect(self.save_config)
        control_layout.addWidget(self.save_config_btn)
        
        main_layout.addLayout(control_layout)
        
        # 日志区域
        log_group = QGroupBox('日志')
        log_layout = QVBoxLayout()
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        log_layout.addWidget(self.log_text)
        log_group.setLayout(log_layout)
        main_layout.addWidget(log_group)
    
    def add_course(self):
        jxb = self.jxb_input.text().strip()
        kcbh = self.kcbh_input.text().strip()
        kclb = self.kclb_input.text().strip()
        kch_type = self.kch_type_input.text().strip()
        
        if not jxb or not kcbh:
            QMessageBox.warning(self, '警告', '教学班号和课程编号不能为空')
            return
        
        course = {
            "jxb": jxb,
            "kcbh": kcbh,
            "xkzt": "1",
            "kclb": kclb,
            "syxs": "0",
            "sd[]": "2ab",
            "zc[]": "11111111111111110000",
            "isOver": "0",
            "kchType": kch_type
        }
        
        self.course_list.append(course)
        item = QListWidgetItem(f"课程编号: {kcbh} | 教学班: {jxb}")
        self.course_list_widget.addItem(item)
        self.jxb_input.clear()
        self.kcbh_input.clear()
        self.log(f"添加课程成功: {kcbh}")
    
    def clear_courses(self):
        self.course_list.clear()
        self.course_list_widget.clear()
        self.log("已清空所有课程")
    
    def start_hunting(self):
        if not self.cookie_input.text().strip():
            QMessageBox.warning(self, '警告', '请输入Cookie')
            return
        
        if not self.course_list:
            QMessageBox.warning(self, '警告', '请至少添加一门课程')
            return
        
        self.running = True
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.log("开始抢课...")
        
        self.thread = threading.Thread(target=self.try_select_any_course)
        self.thread.daemon = True
        self.thread.start()
    
    def stop_hunting(self):
        self.running = False
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.log("已停止抢课")
    
    def try_select_any_course(self):
        headers = {
            "User-Agent": "Mozilla/5.0",
            "Cookie": self.cookie_input.text().strip(),
            "Referer": self.referer_input.text().strip(),
        }
        
        url = self.url_input.text().strip()
        interval = self.interval_input.value()
        
        while self.running:
            for idx, data in enumerate(self.course_list):
                if not self.running:
                    break
                
                try:
                    response = requests.post(url, headers=headers, data=data, timeout=10)
                    if response.status_code == 200:
                        if '"code":0' in response.text or "成功" in response.text or "ok" in response.text:
                            self.log(f"✅ 成功抢到第 {idx+1} 门课！课程编号：{data['kcbh']}")
                            self.running = False
                            break
                        elif "已选过相同课程" in response.text or "不能重复" in response.text:
                            self.log(f"⚠️ 第 {idx+1} 门课已选过，跳过")
                        elif "已满" in response.text:
                            self.log(f"⛔️ 第 {idx+1} 门课已满，等待重试...")
                        else:
                            self.log(f"❓ 第 {idx+1} 门课返回：{response.text[:150]}")
                    else:
                        self.log(f"⚠️ 请求失败，状态码：{response.status_code}")
                except Exception as e:
                    self.log(f"❌ 请求异常：{str(e)}")
                
                time.sleep(random.uniform(interval - 1, interval + 1))
            
            if self.running:
                self.log("所有课程均未成功，继续重试...")
                time.sleep(2)
        
        if not self.running:
            self.log("抢课结束")
    
    def log(self, message):
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_message = f"[{timestamp}] {message}"
        self.update_signal.emit(log_message)
    
    def update_log(self, message):
        self.log_text.append(message)
        self.log_text.ensureCursorVisible()
    
    def save_config(self):
        config = {
            'cookie': self.cookie_input.text().strip(),
            'referer': self.referer_input.text().strip(),
            'url': self.url_input.text().strip(),
            'interval': self.interval_input.value(),
            'courses': self.course_list
        }
        
        try:
            with open('config.json', 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
            self.log("配置保存成功")
        except Exception as e:
            self.log(f"配置保存失败: {str(e)}")
    
    def load_config(self):
        try:
            with open('config.json', 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            self.cookie_input.setText(config.get('cookie', ''))
            self.referer_input.setText(config.get('referer', 'http://xk1.cqupt.edu.cn/xuanke.php'))
            self.url_input.setText(config.get('url', 'http://xk1.cqupt.edu.cn/xkPost.php'))
            self.interval_input.setValue(config.get('interval', 3))
            
            self.course_list = config.get('courses', [])
            for course in self.course_list:
                item = QListWidgetItem(f"课程编号: {course['kcbh']} | 教学班: {course['jxb']}")
                self.course_list_widget.addItem(item)
            
            self.log("配置加载成功")
        except FileNotFoundError:
            self.log("配置文件不存在，使用默认配置")
        except Exception as e:
            self.log(f"配置加载失败: {str(e)}")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = CourseHunterApp()
    window.show()
    sys.exit(app.exec_())