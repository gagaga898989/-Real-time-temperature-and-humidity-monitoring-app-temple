from flask import Flask, render_template, jsonify
from flask_socketio import SocketIO, emit
from threading import Thread
import time
from datetime import datetime
import requests

app = Flask(__name__)
socketio = SocketIO(app)

is_collecting = False  # データ収集のフラグ
data_points = []       # データの履歴を保存


def collect_data():
    global is_collecting
    while is_collecting:
        try:
            with app.app_context():
                # APIからデータを取得
                response = requests.get("http://10.133.4.110:5000/api")
                response.raise_for_status()
                data = response.json()

                temp = data.get("temp", 0)
                hum = data.get("hum", 0)
                recorded_at_str = data.get("recorded_at", "")
                recorded_at = datetime.strptime(recorded_at_str, "%Y-%m-%d %H:%M:%S")

                # データを保存
                data_points.append({"time": recorded_at.strftime("%H:%M:%S"), "temp": temp, "hum": hum})

                # クライアントにリアルタイム更新を通知
                socketio.emit("new_data", {"time": recorded_at.strftime("%H:%M:%S"), "temp": temp, "hum": hum})

                print(f"データ記録: 時刻={recorded_at}, 温度={temp}, 湿度={hum}")
        except Exception as e:
            print(f"データ収集エラー: {e}")
        
        time.sleep(10)  # 10秒ごとに更新


@app.route("/")
def index():
    return render_template("index.html", data_points=data_points)


@app.route("/start", methods=["POST"])
def start_collection():
    global is_collecting
    if not is_collecting:
        is_collecting = True
        thread = Thread(target=collect_data)
        thread.start()
    return jsonify({"status": "started"})


@app.route("/stop", methods=["POST"])
def stop_collection():
    global is_collecting
    is_collecting = False
    return jsonify({"status": "stopped"})
