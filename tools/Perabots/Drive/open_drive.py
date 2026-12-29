"""Visible launcher for a local session. Reuse an existing bridge if available."""
import http.client
import threading
import webbrowser
import bridge

def main():
    c = http.client.HTTPConnection(bridge.HOST, timeout=1)
    try:
        c.request('GET', '/')
        if b'GuardianBot' in c.getresponse().read():
            webbrowser.open(bridge.URL)
        else:
            print('Port 8765 is occupied by another application.')
    except ConnectionRefusedError:
        threading.Timer(1.3, webbrowser.open, args=[bridge.URL]).start()
        bridge.uvicorn.run(bridge.app, host='127.0.0.1', port=8765,
                           access_log=False, ws='wsproto', proxy_headers=False)
    finally:
        c.close()

if __name__=='__main__':
    main()
