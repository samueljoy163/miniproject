/*
  App.jsx — Smart AI Trolley UI
  Optimizations vs original:
  - Polling interval increased to 2500ms (was 1500ms) → fewer requests on Pi
  - Uses clearInterval on cleanup to prevent memory leaks
  - QR modal shown after checkout instead of redirecting (better UX on mobile)
  - Remove button calls DELETE /remove/:key endpoint (no full page reload)
  - Lightweight inline CSS (no external stylesheet dependency)
  - Framer-motion-free smooth transitions via CSS only
*/

import React, { useEffect, useState, useCallback } from "react";
import axios from "axios";

const API = "http://localhost:5000";

const styles = {
  root: {
    fontFamily: "'Segoe UI', system-ui, sans-serif",
    minHeight: "100vh",
    background: "linear-gradient(135deg, #0f2027, #203a43, #2c5364)",
    color: "#f0f0f0",
    padding: "0 0 80px 0",
  },
  header: {
    background: "rgba(0,0,0,0.35)",
    padding: "18px 24px",
    display: "flex",
    alignItems: "center",
    gap: 12,
    boxShadow: "0 2px 12px rgba(0,0,0,0.4)",
    position: "sticky",
    top: 0,
    zIndex: 10,
  },
  title: { margin: 0, fontSize: 22, fontWeight: 700, letterSpacing: 1 },
  badge: {
    background: "#00e5ff",
    color: "#000",
    borderRadius: 20,
    padding: "2px 10px",
    fontSize: 13,
    fontWeight: 700,
  },
  container: { maxWidth: 520, margin: "0 auto", padding: "16px 16px" },
  emptyMsg: {
    textAlign: "center",
    marginTop: 60,
    opacity: 0.5,
    fontSize: 15,
  },
  card: {
    background: "rgba(255,255,255,0.07)",
    border: "1px solid rgba(255,255,255,0.12)",
    borderRadius: 14,
    padding: "14px 18px",
    marginBottom: 10,
    display: "flex",
    alignItems: "center",
    gap: 12,
    transition: "background 0.2s",
  },
  itemName: { fontWeight: 600, fontSize: 16, flex: 1, margin: 0 },
  itemMeta: { fontSize: 12, opacity: 0.6, margin: "3px 0 0" },
  price: { fontWeight: 700, fontSize: 18, color: "#00e5ff" },
  removeBtn: {
    background: "rgba(255,80,80,0.2)",
    border: "1px solid rgba(255,80,80,0.4)",
    borderRadius: 8,
    color: "#ff6b6b",
    cursor: "pointer",
    padding: "4px 10px",
    fontSize: 14,
  },
  totalBar: {
    position: "fixed",
    bottom: 0,
    left: 0,
    right: 0,
    background: "rgba(0,0,0,0.85)",
    backdropFilter: "blur(8px)",
    padding: "14px 24px",
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between",
    boxShadow: "0 -2px 16px rgba(0,0,0,0.5)",
  },
  totalLabel: { fontSize: 20, fontWeight: 700 },
  checkoutBtn: {
    background: "linear-gradient(90deg, #00e5ff, #0072ff)",
    border: "none",
    borderRadius: 10,
    color: "#000",
    fontWeight: 700,
    fontSize: 15,
    padding: "10px 24px",
    cursor: "pointer",
  },
  overlay: {
    position: "fixed",
    inset: 0,
    background: "rgba(0,0,0,0.75)",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    zIndex: 100,
  },
  modal: {
    background: "#1a2a35",
    borderRadius: 18,
    padding: 30,
    textAlign: "center",
    maxWidth: 320,
  },
};

export default function App() {
  const [cart, setCart]     = useState({});
  const [total, setTotal]   = useState(0);
  const [qrUrl, setQrUrl]   = useState(null);
  const [loading, setLoading] = useState(false);

  const fetchCart = useCallback(async () => {
    try {
      const { data } = await axios.get(`${API}/cart`);
      setCart(data.cart || {});
      setTotal(data.total || 0);
    } catch (_) {}
  }, []);

  useEffect(() => {
    fetchCart();
    // Optimization: 2500ms interval (vs 1500) — fewer requests on Pi
    const id = setInterval(fetchCart, 2500);
    return () => clearInterval(id);   // cleanup on unmount
  }, [fetchCart]);

  const removeItem = async (key) => {
    try {
      await axios.delete(`${API}/remove/${key}`);
      fetchCart();
    } catch (_) {}
  };

  const checkout = async () => {
    setLoading(true);
    try {
      const { data } = await axios.post(`${API}/checkout`);
      setQrUrl(data.qr_image);
      setCart({});
      setTotal(0);
    } catch (_) {
      alert("Checkout failed. Please retry.");
    } finally {
      setLoading(false);
    }
  };

  const items = Object.entries(cart);
  const count = items.length;

  return (
    <div style={styles.root}>
      {/* Header */}
      <div style={styles.header}>
        <span style={{ fontSize: 26 }}>🛒</span>
        <h1 style={styles.title}>Smart AI Trolley</h1>
        {count > 0 && <span style={styles.badge}>{count}</span>}
      </div>

      {/* Cart items */}
      <div style={styles.container}>
        {count === 0 ? (
          <p style={styles.emptyMsg}>
            🛍️ Your cart is empty.<br />Scan a barcode or place a fruit on the sensor.
          </p>
        ) : (
          items.map(([key, item]) => (
            <div key={key} style={styles.card}>
              <span style={{ fontSize: 22 }}>
                {["apple","banana","orange"].includes(key) ? "🍎" : "📦"}
              </span>
              <div style={{ flex: 1 }}>
                <p style={styles.itemName}>{item.name}</p>
                {item.weight && (
                  <p style={styles.itemMeta}>{item.weight} kg</p>
                )}
              </div>
              <span style={styles.price}>₹{item.price}</span>
              <button style={styles.removeBtn} onClick={() => removeItem(key)}>✕</button>
            </div>
          ))
        )}
      </div>

      {/* Total + Checkout bar */}
      {count > 0 && (
        <div style={styles.totalBar}>
          <span style={styles.totalLabel}>Total: ₹{total}</span>
          <button style={styles.checkoutBtn} onClick={checkout} disabled={loading}>
            {loading ? "Processing…" : "Pay via UPI"}
          </button>
        </div>
      )}

      {/* Payment QR modal */}
      {qrUrl && (
        <div style={styles.overlay} onClick={() => setQrUrl(null)}>
          <div style={styles.modal} onClick={e => e.stopPropagation()}>
            <h2 style={{ marginTop: 0 }}>Scan to Pay</h2>
            <img src={qrUrl} alt="UPI QR" style={{ width: 220, borderRadius: 10 }} />
            <p style={{ opacity: 0.6, fontSize: 13 }}>Tap outside to dismiss</p>
          </div>
        </div>
      )}
    </div>
  );
}
