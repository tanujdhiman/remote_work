import { io } from "socket.io-client";

class SocketService {
  constructor() {
    this.socket = null;
    this.reconnectAttempts = 0;
    this.maxReconnectAttempts = 10;
    this.reconnectDelay = 2000;
    this.connectionPromise = null;
    this.isConnecting = false;
    this.listeners = new Map();
  }

  connect() {
    if (this.socket && this.socket.connected) {
      console.log("✅ Socket already connected");
      return Promise.resolve(this.socket);
    }

    if (this.connectionPromise && this.isConnecting) {
      console.log("⏳ Connection already in progress...");
      return this.connectionPromise;
    }

    console.log("🔌 Attempting to connect to Socket.IO...");
    this.isConnecting = true;

    this.connectionPromise = new Promise((resolve, reject) => {
      const isNgrok =
        window.location.hostname.includes("ngrok-free.app") ||
        window.location.hostname.includes("ngrok.io") ||
        window.location.hostname.includes("ngrok.app");

      let socketUrl;
      if (isNgrok) {
        socketUrl = window.location.origin;
      } else if (
        window.location.hostname === "localhost" ||
        window.location.hostname === "127.0.0.1"
      ) {
        socketUrl = "/";
      } else {
        socketUrl = window.location.origin;
      }

      console.log(
        `🌐 Socket connecting to: ${socketUrl} (isNgrok: ${isNgrok})`
      );
      console.log(`🌐 Current hostname: ${window.location.hostname}`);

      const socketOptions = {
        withCredentials: true,
        transports: ["websocket"],
        upgrade: !isNgrok,
        timeout: 15000,
        reconnection: true,
        reconnectionAttempts: this.maxReconnectAttempts,
        reconnectionDelay: this.reconnectDelay,
        reconnectionDelayMax: 10000,
        forceNew: false,
        autoConnect: true,
        randomizationFactor: 0.5,
      };

      // FIXED: Remove User-Agent header as it's unsafe
      if (isNgrok) {
        socketOptions.extraHeaders = {
          "ngrok-skip-browser-warning": "true",
          Accept: "application/json",
          "Cache-Control": "no-cache",
          // Removed 'User-Agent': navigator.userAgent - this is unsafe
        };
        socketOptions.transports = ["websocket"];
        socketOptions.upgrade = false;
        socketOptions.rememberUpgrade = false;
      }

      if (this.socket) {
        this.socket.removeAllListeners();
        this.socket.disconnect();
      }

      this.socket = io(socketUrl, socketOptions);

      const connectionTimeout = setTimeout(() => {
        console.error("❌ Socket.IO connection timeout after 20 seconds");
        this.isConnecting = false;
        this.connectionPromise = null;

        if (this.socket) {
          this.socket.disconnect();
        }

        reject(new Error("Socket.IO connection timeout"));
      }, 20000);

      this.socket.on("connect", () => {
        clearTimeout(connectionTimeout);
        console.log("✅ Socket.IO connected successfully");
        console.log("   Socket ID:", this.socket.id);
        console.log("   Transport:", this.socket.io.engine.transport.name);
        console.log("   URL:", this.socket.io.uri);

        this.reconnectAttempts = 0;
        this.isConnecting = false;
        this.connectionPromise = null;

        this.performConnectionTest()
          .then(() => {
            console.log("✅ Connection test passed");
            resolve(this.socket);
          })
          .catch((err) => {
            console.warn(
              "⚠️ Connection test failed, but socket is connected:",
              err.message
            );
            resolve(this.socket);
          });
      });

      this.socket.on("connect_error", (error) => {
        clearTimeout(connectionTimeout);
        console.error("❌ Socket.IO connection error:", error.message);
        console.error("   Error type:", error.type);
        console.error("   Error description:", error.description);

        if (isNgrok) {
          console.error("🔧 Ngrok troubleshooting:");
          console.error("   1. Check if Flask server is running on port 5000");
          console.error("   2. Verify ngrok tunnel is active: ngrok http 5000");
          console.error(
            "   3. Check CORS settings in app.py include your ngrok URL"
          );
          console.error("   4. Try refreshing the page or restarting ngrok");
        }

        this.isConnecting = false;
        this.connectionPromise = null;

        if (this.reconnectAttempts === 0) {
          reject(error);
        } else {
          console.log("🔄 Will retry connection...");
        }
      });

      this.setupEventHandlers();
    });

    return this.connectionPromise;
  }

  setupEventHandlers() {
    if (!this.socket) return;

    this.socket.on("disconnect", (reason) => {
      console.log("🔌 Socket.IO disconnected:", reason);
      this.isConnecting = false;

      if (reason === "io server disconnect") {
        console.log(
          "🔄 Server initiated disconnect, attempting to reconnect..."
        );
        this.handleReconnect();
      } else if (reason === "transport close" || reason === "transport error") {
        console.log("🔄 Network issue detected, attempting to reconnect...");
        this.handleReconnect();
      } else if (reason === "io client disconnect") {
        console.log("ℹ️ Client initiated disconnect, not reconnecting");
      } else {
        console.log("🔄 Unexpected disconnect, attempting to reconnect...");
        this.handleReconnect();
      }
    });

    this.socket.on("reconnect", (attemptNumber) => {
      console.log("✅ Socket.IO reconnected after", attemptNumber, "attempts");
      this.reconnectAttempts = 0;
      this.isConnecting = false;

      this.performConnectionTest()
        .then(() => console.log("✅ Reconnection test passed"))
        .catch((err) =>
          console.warn("⚠️ Reconnection test failed:", err.message)
        );
    });

    this.socket.on("reconnect_attempt", (attemptNumber) => {
      console.log("🔄 Reconnection attempt", attemptNumber);
    });

    this.socket.on("reconnect_error", (error) => {
      console.error("❌ Socket.IO reconnection error:", error.message);
    });

    this.socket.on("reconnect_failed", () => {
      console.error(
        "❌ Socket.IO reconnection failed after",
        this.maxReconnectAttempts,
        "attempts"
      );
      console.error("💡 Troubleshooting steps:");
      console.error(
        "   1. Check if your Flask backend is running on port 5000"
      );
      console.error("   2. Verify network connectivity");

      if (window.location.hostname.includes("ngrok")) {
        console.error("   3. Verify ngrok tunnel is active");
        console.error("   4. Check ngrok dashboard for any issues");
        console.error("   5. Try restarting ngrok: ngrok http 5000");
      }

      this.isConnecting = false;
    });

    this.socket.on("error", (error) => {
      console.error("❌ Socket.IO error:", error);
    });

    this.socket.on("ping", () => {
      console.log("🏓 Socket.IO ping");
    });

    this.socket.on("pong", (ms) => {
      console.log("🏓 Socket.IO pong (latency:", ms, "ms)");
    });

    this.socket.on("upgrade", () => {
      console.log(
        "⬆️ Socket transport upgraded to:",
        this.socket.io.engine.transport.name
      );
    });

    this.socket.on("upgradeError", (error) => {
      console.error("❌ Socket transport upgrade error:", error);
    });

    if (this.socket.io && this.socket.io.engine) {
      this.socket.io.engine.on("packet", (packet) => {
        if (packet.type === "message") {
          console.log("📦 Socket packet:", packet);
        }
      });
    }
  }

  handleReconnect() {
    if (this.isConnecting) {
      console.log("⏳ Already attempting to reconnect...");
      return;
    }

    if (this.reconnectAttempts < this.maxReconnectAttempts) {
      this.reconnectAttempts++;
      const delay =
        this.reconnectDelay * Math.pow(1.5, this.reconnectAttempts - 1);

      console.log(
        `🔄 Scheduling reconnection attempt ${this.reconnectAttempts}/${this.maxReconnectAttempts} in ${delay}ms...`
      );

      setTimeout(() => {
        if (this.socket && !this.socket.connected && !this.isConnecting) {
          console.log(
            `🔄 Executing reconnection attempt ${this.reconnectAttempts}...`
          );
          this.forceReconnect();
        }
      }, delay);
    } else {
      console.error("❌ Max reconnection attempts reached");
      console.error("💡 Manual troubleshooting required:");
      console.error("   1. Check Flask backend on port 5000");
      console.error("   2. Verify network connectivity");
      console.error("   3. Try refreshing the page");
    }
  }

  forceReconnect() {
    console.log("🔄 Force reconnecting socket...");

    if (this.socket) {
      this.socket.removeAllListeners();
      this.socket.disconnect();
    }

    this.socket = null;
    this.connectionPromise = null;
    this.isConnecting = false;

    return this.connect();
  }

  disconnect() {
    if (this.socket) {
      console.log("🔌 Manually disconnecting socket...");
      this.socket.removeAllListeners();
      this.socket.disconnect();
      this.socket = null;
    }
    this.connectionPromise = null;
    this.isConnecting = false;
    this.reconnectAttempts = 0;
  }

  emit(event, data, callback) {
    if (this.socket && this.socket.connected) {
      console.log("📤 Emitting event:", event, data);
      if (callback) {
        this.socket.emit(event, data, callback);
      } else {
        this.socket.emit(event, data);
      }
    } else {
      console.warn("⚠️ Socket not connected, cannot emit event:", event);
      console.warn(
        "   Current socket state:",
        this.socket ? "exists but disconnected" : "null"
      );

      if (!this.isConnecting) {
        console.warn("   Attempting to reconnect...");
        this.connect()
          .then(() => {
            console.log("✅ Reconnected, emitting event:", event);
            if (callback) {
              this.socket.emit(event, data, callback);
            } else {
              this.socket.emit(event, data);
            }
          })
          .catch((err) => {
            console.error("❌ Failed to reconnect for emit:", err.message);
          });
      }
    }
  }

  on(event, callback) {
    if (this.socket) {
      this.socket.on(event, callback);
    } else {
      console.warn("⚠️ Socket not initialized, storing listener for:", event);
      if (!this.listeners.has(event)) {
        this.listeners.set(event, []);
      }
      this.listeners.get(event).push(callback);
    }
  }

  off(event, callback) {
    if (this.socket) {
      if (callback) {
        this.socket.off(event, callback);
      } else {
        this.socket.off(event);
      }
    }

    if (this.listeners.has(event) && callback) {
      const callbacks = this.listeners.get(event);
      const index = callbacks.indexOf(callback);
      if (index > -1) {
        callbacks.splice(index, 1);
      }
    }
  }

  isConnected() {
    return this.socket && this.socket.connected;
  }

  getConnectionState() {
    if (!this.socket) return "disconnected";
    if (this.isConnecting) return "connecting";
    if (this.socket.connected) return "connected";
    return "disconnected";
  }

  async performConnectionTest() {
    return new Promise((resolve, reject) => {
      if (!this.socket || !this.socket.connected) {
        reject(new Error("Socket not connected"));
        return;
      }

      console.log("🧪 Testing socket connection...");

      const timeout = setTimeout(() => {
        console.error("❌ Connection test timeout");
        reject(new Error("Connection test timeout"));
      }, 5000);

      // FIXED: Remove User-Agent from test data as well
      const testData = {
        timestamp: Date.now(),
        client_info: {
          url: window.location.href,
          // Removed userAgent as it's not needed and can cause issues
          hostname: window.location.hostname,
        },
      };

      this.socket.emit("test_connection", testData, (response) => {
        clearTimeout(timeout);
        console.log("📡 Test response received:", response);

        if (response && (response.status === "ok" || response.message)) {
          console.log("✅ Connection test successful");
          resolve(true);
        } else {
          console.error("❌ Invalid test response:", response);
          reject(new Error("Invalid response from server"));
        }
      });

      const testListener = (data) => {
        clearTimeout(timeout);
        console.log("📡 Test event response received:", data);
        this.socket.off("test_response", testListener);
        resolve(true);
      };

      this.socket.on("test_response", testListener);
    });
  }

  testConnection() {
    return this.performConnectionTest();
  }

  getDebugInfo() {
    const info = {
      connected: this.isConnected(),
      connecting: this.isConnecting,
      reconnectAttempts: this.reconnectAttempts,
      maxReconnectAttempts: this.maxReconnectAttempts,
      currentUrl: window.location.href,
      isNgrok: window.location.hostname.includes("ngrok"),
      socketExists: !!this.socket,
      transport: this.socket?.io?.engine?.transport?.name || "unknown",
    };

    if (this.socket) {
      info.socketId = this.socket.id;
      info.engineReadyState = this.socket.io?.engine?.readyState;
      info.engineTransport = this.socket.io?.engine?.transport?.name;
    }

    return info;
  }
}

const socketService = new SocketService();

const debugSocketConnection = () => {
  console.log("🔍 Socket Debug Information:");
  const info = socketService.getDebugInfo();
  Object.entries(info).forEach(([key, value]) => {
    console.log(`   ${key}:`, value);
  });

  if (socketService.isConnected()) {
    console.log("🧪 Running connection test...");
    socketService
      .testConnection()
      .then(() => console.log("✅ Socket test successful"))
      .catch((err) => console.error("❌ Socket test failed:", err.message));
  } else {
    console.log("❌ Socket not connected, cannot test");
  }
};

if (typeof window !== "undefined") {
  window.debugSocket = debugSocketConnection;
  window.socketService = socketService;
}

export const socket = socketService;
export default socketService;
