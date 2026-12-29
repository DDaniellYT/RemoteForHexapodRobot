import socket
import json
from http.server import BaseHTTPRequestHandler, HTTPServer

HEXAPOD_IP = "192.168.137.158" # Spider IP
UDP_PORT = 5005
WEB_PORT = 8080 # Port for iPhone web browser

# Setup UDP Socket to talk to Robot
udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

HTML_PAGE = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <title>HEXAPOD CONTROL</title>
    <style>
        body { 
            font-family: -apple-system, BlinkMacSystemFont, sans-serif; 
            background: #1a2125; 
            color: white; 
            display: flex; 
            flex-direction: column; 
            align-items: center; 
            justify-content: flex-start; 
            padding-top: 40px;
            height: 100vh; 
            margin: 0;
            overflow: hidden; 
            touch-action: none; 
            -webkit-touch-callout: none;
            -webkit-user-select: none;
        }

        h2 { 
          margin-top: 0; 
          margin-bottom: 30px; 
          color: #f8fafc; 
          letter-spacing: 1px; 
        }

        .row { 
          display: flex; 
          gap: 15px; 
          margin-bottom: 25px; 
          width: 100%; 
          justify-content: center; 
        }
        
        button {
            -webkit-appearance: none; 
            border: none; 
            border-radius: 12px; 
            color: white; 
            font-weight: bold;
            transition: all 0.1s;
            touch-action: manipulation;
        }
      
        button:active { 
          transform: translateY(4px); 
          box-shadow: none !important; 
        }

        .btn-global { 
          width: 100px; 
          height: 55px; 
          font-size: 14px; 
        }
        .btn-wake { 
          background: #FFFBF4; 
          box-shadow: 0 5px 0 grey;
          color: black; 

        }
        .btn-sleep { 
          background: #64748b; 
          box-shadow: 0 5px 0 #334155; 
        }
        .btn-stop { 
          background: #a41728; 
          box-shadow: 0 5px 0 #6B0F1A; 
        }

        .btn-mode { 
          width: 157px; 
          height: 60px; 
          font-size: 18px; 
          background: #9A48D0; 
          box-shadow: 0 5px 0 #692695; 
          color: white; 
        }

        .btn-terrain { 
          width: 157px; 
          height: 60px; 
          font-size: 16px; 
          background: #F18634; 
          box-shadow: 0 5px 0 #a16207; 
          color: white; 
        }        
      
        .active-mode { 
          background: #334155 !important; 
          box-shadow: 0 5px 0 #0f172a !important; 
          color: #94a3b8 !important; 
        }
        
        .d-pad { 
          display: grid; 
          grid-template-columns: 80px 80px 80px; 
          grid-template-rows: 80px 80px 80px; 
          gap: 15px; 
          margin-top: 20px; 
        }
        .d-btn { 
          background: #3b82f6; 
          border-radius: 50%; 
          font-size: 32px; 
          box-shadow: 0 5px 0 #1d4ed8; 
          display: flex; 
          align-items: center; 
          justify-content: center; 
          user-select: none; 
        }
        .empty { 
          visibility: hidden; 
        }

        .btn-start-auto { 
            width: 122px;         
            height: 122px; 
            border-radius: 50%;   
            font-size: 20px; 
            background: #6DBE47;  
            box-shadow: 0 8px 0 #237414; 
            margin-top: 20px; 
            display: flex;        
            align-items: center; 
            justify-content: center;
        }

        #manual-container { 
          display: grid; 
        } 
        #auto-container { 
          display: none; 
          flex-direction: column; 
          align-items: center; 
          margin-top: 10px; 
          width: 100%; 
        } 
    </style>
</head>
<body>
    <h2>SPIDEY CONTROL</h2>

    <div class="row">
        <button class="btn-global btn-wake" onclick="sendRawCmd('MANUAL', 'FLAT', 'NEUTRAL')">WAKE UP</button>
        <button class="btn-global btn-sleep" onclick="sendRawCmd('MANUAL', 'FLAT', 'SLEEP')">SLEEP</button>
        <button class="btn-global btn-stop" onclick="sendAction('STOP')">STOP</button>
    </div>

    <div class="row">
        <button id="btn-man" class="btn-mode active-mode" onclick="setMode('MANUAL')">MAN</button>
        <button id="btn-auto" class="btn-mode" onclick="setMode('AUTO')">AUTO</button>
    </div>

    <div id="manual-container" style="display: flex; flex-direction: column; align-items: center;">
        <div class="d-pad">
            <div class="empty"></div>
            <button class="d-btn" onpointerdown="startAction(event, 'FWD')" onpointerup="stopAction(event)" onpointercancel="stopAction(event)" oncontextmenu="return false;">▲</button>
            <div class="empty"></div>
            
            <button class="d-btn" onpointerdown="startAction(event, 'LEFT')" onpointerup="stopAction(event)" onpointercancel="stopAction(event)" oncontextmenu="return false;">◀</button>
            <div class="empty"></div>
            <button class="d-btn" onpointerdown="startAction(event, 'RIGHT')" onpointerup="stopAction(event)" onpointercancel="stopAction(event)" oncontextmenu="return false;">▶</button>
            
            <div class="empty"></div>
            <button class="d-btn" onpointerdown="startAction(event, 'BWD')" onpointerup="stopAction(event)" onpointercancel="stopAction(event)" oncontextmenu="return false;">▼</button>
            <div class="empty"></div>
        </div>
        
        <button class="btn-global" style="background: #D02CD3; box-shadow: 0 5px 0 #641565; margin-top: 30px; width: 270px; font-size: 18px;" onclick="sendAction('DANCE')"> CRAB DANCE</button>
    </div>

        <div id="auto-container">
        <div class="row" style="margin-bottom: 30px;">
            <button id="btn-even" class="btn-terrain active-mode" onclick="setTerrain('FLAT')">EVEN</button>
            <button id="btn-uneven" class="btn-terrain" onclick="setTerrain('UNEVEN')">UNEVEN</button>
        </div>
        <button class="btn-start-auto" onclick="sendAction('START')">START AUTO</button>

        <button class="btn-global" style="background: #20b2aa; box-shadow: 0 5px 0 #0f766e; margin-top: 30px; width: 270px; font-size: 18px;" onclick="sendAction('BALANCE')">BALANCE</button>
    </div>

    <script>
        let currentMode = 'MANUAL';
        let currentTerrain = 'FLAT';

        function setMode(newMode) {
            currentMode = newMode;
            document.getElementById('btn-man').classList.toggle('active-mode', currentMode === 'MANUAL');
            document.getElementById('btn-auto').classList.toggle('active-mode', currentMode === 'AUTO');
            
            if (currentMode === 'MANUAL') {
                document.getElementById('manual-container').style.display = 'flex';
                document.getElementById('auto-container').style.display = 'none';
                sendRawCmd('MANUAL', currentTerrain, 'STOP'); 
            } else {
                document.getElementById('manual-container').style.display = 'none';
                document.getElementById('auto-container').style.display = 'flex';
                sendRawCmd('AUTO', currentTerrain, 'STOP'); 
            }
        }

        function setTerrain(newTerrain) {
            currentTerrain = newTerrain;
            document.getElementById('btn-even').classList.toggle('active-mode', currentTerrain === 'FLAT');
            document.getElementById('btn-uneven').classList.toggle('active-mode', currentTerrain === 'UNEVEN');
            sendRawCmd('AUTO', currentTerrain, 'STOP');
        }

        // --- NEW HOLD-TO-MOVE LOGIC ---
        function startAction(e, action) {
            e.preventDefault(); // Stops iOS magnifying glass
            if (navigator.vibrate) navigator.vibrate(50);
            sendRawCmd(currentMode, currentTerrain, action);
        }

        function stopAction(e) {
            e.preventDefault();
            sendRawCmd(currentMode, currentTerrain, 'STOP');
        }
        
        function sendAction(action) {
            sendRawCmd(currentMode, currentTerrain, action);
        }

        function sendRawCmd(mode, terrain, action) {
            fetch('/command', {
                method: 'POST',
                body: JSON.stringify({ mode: mode, terrain: terrain, action: action })
            });
        }
    </script>
</body>
</html>
"""

class HexapodRelayServer(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        
        self.send_header('Content-type', 'text/html; charset=utf-8') 
        self.end_headers()
        self.wfile.write(HTML_PAGE.encode('utf-8'))

    def do_POST(self):
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)
        data = json.loads(post_data.decode('utf-8'))
        
        msg = f"{data['mode']}|{data['terrain']}|{data['action']}"
        udp_sock.sendto(msg.encode('utf-8'), (HEXAPOD_IP, UDP_PORT))
        print(f"Relayed to Robot: {msg}")
        
        self.send_response(200)
        self.end_headers()

server = HTTPServer(('0.0.0.0', WEB_PORT), HexapodRelayServer)
print(f"Middleman Web Server running. Open your iPhone Safari and go to: http://[YOUR_PC_IP_ADDRESS]:{WEB_PORT}")
server.serve_forever()

