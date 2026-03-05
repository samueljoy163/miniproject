import React, { useEffect, useState, useCallback } from "react";
import axios from "axios";

const API = `http://${window.location.host}`;
const isMobile = () => /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent);

const S = {
  root: { fontFamily: "'Segoe UI', system-ui, sans-serif", minHeight: "100vh", background: "linear-gradient(135deg, #0f2027, #203a43, #2c5364)", color: "#f0f0f0", padding: "0 0 90px 0" },
  center: { display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", minHeight: "100vh", padding: 24 },
  box: { background: "rgba(255,255,255,0.07)", border: "1px solid rgba(255,255,255,0.15)", borderRadius: 24, padding: "36px 40px", maxWidth: 400, width: "100%", textAlign: "center" },
  title: { fontSize: 28, fontWeight: 800, margin: "0 0 6px", letterSpacing: 1 },
  sub: { fontSize: 15, opacity: 0.55, margin: "0 0 24px" },
  qrImg: { width: 230, height: 230, borderRadius: 16, background: "#fff", padding: 8 },
  qrUrl: { marginTop: 16, fontSize: 13, opacity: 0.45, wordBreak: "break-all" },
  hint: { marginTop: 14, fontSize: 14, opacity: 0.75, background: "rgba(0,229,255,0.08)", border: "1px solid rgba(0,229,255,0.2)", borderRadius: 10, padding: "10px 16px" },
  icon: { fontSize: 52, marginBottom: 8 },
  input: { width: "100%", padding: "13px 16px", borderRadius: 12, border: "1px solid rgba(255,255,255,0.2)", background: "rgba(255,255,255,0.08)", color: "#fff", fontSize: 16, outline: "none", boxSizing: "border-box", marginBottom: 12, textAlign: "center" },
  primaryBtn: { width: "100%", background: "linear-gradient(90deg, #00e5ff, #0072ff)", border: "none", borderRadius: 12, color: "#000", fontWeight: 700, fontSize: 16, padding: "13px 0", cursor: "pointer" },
  header: { background: "rgba(0,0,0,0.45)", padding: "14px 18px", display: "flex", alignItems: "center", gap: 10, position: "sticky", top: 0, zIndex: 10, boxShadow: "0 2px 12px rgba(0,0,0,0.4)" },
  headerTitle: { flex: 1, margin: 0, fontSize: 18, fontWeight: 700 },
  badge: { background: "#00e5ff", color: "#000", borderRadius: 20, padding: "2px 10px", fontSize: 12, fontWeight: 700 },
  clearBtn: { background: "rgba(255,60,60,0.2)", border: "1px solid rgba(255,60,60,0.5)", borderRadius: 8, color: "#ff6b6b", cursor: "pointer", padding: "5px 12px", fontSize: 12, fontWeight: 600 },
  container: { maxWidth: 520, margin: "0 auto", padding: 16 },
  emptyMsg: { textAlign: "center", marginTop: 80, opacity: 0.5, fontSize: 15, lineHeight: 2 },
  card: { background: "rgba(255,255,255,0.07)", border: "1px solid rgba(255,255,255,0.12)", borderRadius: 14, padding: "13px 15px", marginBottom: 10, display: "flex", alignItems: "center", gap: 10 },
  itemName: { fontWeight: 600, fontSize: 15, flex: 1, margin: 0 },
  itemMeta: { fontSize: 12, opacity: 0.5, margin: "3px 0 0" },
  price: { fontWeight: 700, fontSize: 17, color: "#00e5ff", whiteSpace: "nowrap" },
  priceZero: { fontWeight: 600, fontSize: 12, color: "#ffaa00", whiteSpace: "nowrap", cursor: "pointer", border: "1px dashed #ffaa00", borderRadius: 6, padding: "3px 8px" },
  removeBtn: { background: "rgba(255,80,80,0.15)", border: "1px solid rgba(255,80,80,0.35)", borderRadius: 8, color: "#ff6b6b", cursor: "pointer", padding: "5px 10px", fontSize: 13 },
  divider: { borderTop: "1px solid rgba(255,255,255,0.08)", margin: "14px 0" },
  summaryBox: { background: "rgba(0,229,255,0.05)", border: "1px solid rgba(0,229,255,0.15)", borderRadius: 14, padding: "14px 16px", marginBottom: 10 },
  summaryRow: { display: "flex", justifyContent: "space-between", fontSize: 13, padding: "5px 0", borderBottom: "1px solid rgba(255,255,255,0.05)" },
  summaryTotal: { display: "flex", justifyContent: "space-between", fontSize: 17, fontWeight: 700, padding: "10px 0 0", color: "#00e5ff" },
  totalBar: { position: "fixed", bottom: 0, left: 0, right: 0, background: "rgba(0,0,0,0.88)", backdropFilter: "blur(10px)", padding: "12px 18px", display: "flex", alignItems: "center", justifyContent: "space-between", gap: 10, boxShadow: "0 -2px 16px rgba(0,0,0,0.5)" },
  totalLabel: { fontSize: 18, fontWeight: 700 },
  checkoutBtn: { background: "linear-gradient(90deg, #00e5ff, #0072ff)", border: "none", borderRadius: 10, color: "#000", fontWeight: 700, fontSize: 14, padding: "10px 20px", cursor: "pointer" },
  overlay: { position: "fixed", inset: 0, background: "rgba(0,0,0,0.8)", display: "flex", alignItems: "center", justifyContent: "center", zIndex: 100, padding: 16 },
  modal: { background: "#1a2a35", borderRadius: 18, padding: "26px 22px", textAlign: "center", maxWidth: 340, width: "100%" },
  modalTitle: { marginTop: 0, marginBottom: 8, fontSize: 20 },
  modalInput: { width: "100%", padding: "11px 14px", borderRadius: 10, border: "1px solid rgba(255,255,255,0.2)", background: "rgba(255,255,255,0.08)", color: "#fff", fontSize: 17, textAlign: "center", marginTop: 12, outline: "none", boxSizing: "border-box" },
  saveBtn: { background: "linear-gradient(90deg, #00e5ff, #0072ff)", border: "none", borderRadius: 10, color: "#000", fontWeight: 700, fontSize: 15, padding: "11px 0", cursor: "pointer", marginTop: 12, width: "100%" },
  cancelBtn: { background: "rgba(255,255,255,0.07)", border: "1px solid rgba(255,255,255,0.12)", borderRadius: 10, color: "#ccc", fontWeight: 600, fontSize: 14, padding: "9px 0", cursor: "pointer", marginTop: 8, width: "100%" },
  redBtn: { background: "rgba(255,60,60,0.15)", border: "1px solid rgba(255,60,60,0.4)", borderRadius: 10, color: "#ff6b6b", fontWeight: 700, fontSize: 15, padding: "11px 0", cursor: "pointer", marginTop: 12, width: "100%" },
  skipText: { opacity: 0.4, fontSize: 12, marginTop: 10, cursor: "pointer" },
};

const FRUITS = new Set(["pomegranates", "peaches", "strawberries"]);

function TrolleyScreen() {
  const [qrList, setQrList] = useState([]);

  useEffect(() => {
    axios.get(`${API}/access_info`)
      .then(({ data }) => setQrList(data.qr_list || [{ url: data.url, qr_image: data.qr_image }]))
      .catch(() => setQrList([{ url: window.location.href, qr_image: `${API}/qr/access_qr.png` }]));
  }, []);

  return (
    <div style={{ ...S.root, ...S.center }}>
      <div style={{ ...S.box, maxWidth: qrList.length > 1 ? 700 : 400 }}>
        <div style={{ fontSize: 44, marginBottom: 10 }}>🛒</div>
        <h1 style={S.title}>Smart AI Trolley</h1>
        <p style={S.sub}>Scan a QR code with your phone to start shopping</p>
        <div style={{ display: "flex", gap: 24, justifyContent: "center", flexWrap: "wrap", marginTop: 16 }}>
          {qrList.map((item, i) => (
            <div key={i} style={{ textAlign: "center" }}>
              {item.qr_image
                ? <img src={item.qr_image} alt={`QR ${i+1}`} style={S.qrImg} />
                : <div style={{ ...S.qrImg, display: "flex", alignItems: "center", justifyContent: "center", color: "#555" }}>Loading...</div>
              }
              <p style={{ ...S.qrUrl, marginTop: 8 }}>{item.url}</p>
              <p style={{ fontSize: 12, opacity: 0.5, marginTop: 4 }}>{item.label || ""}</p>
            </div>
          ))}
        </div>
        <p style={{ ...S.hint, marginTop: 20 }}>📷 Open camera app and point at QR code</p>
      </div>
    </div>
  );
}

function LoginScreen({ onLogin }) {
  const [name, setName] = useState("");
  const handle = () => { const t = name.trim(); if (t) onLogin(t); };

  return (
    <div style={{ ...S.root, ...S.center }}>
      <div style={{ ...S.box, maxWidth: 340 }}>
        <div style={S.icon}>👋</div>
        <h2 style={{ ...S.title, fontSize: 24 }}>Welcome!</h2>
        <p style={S.sub}>Enter your name to start shopping</p>
        <input
          style={S.input}
          type="text"
          placeholder="Your name"
          value={name}
          onChange={e => setName(e.target.value)}
          onKeyDown={e => e.key === "Enter" && handle()}
          autoFocus
        />
        <button style={S.primaryBtn} onClick={handle}>Start Shopping →</button>
      </div>
    </div>
  );
}

function CartApp({ user, onLogout }) {
  const [cart, setCart] = useState({});
  const [total, setTotal] = useState(0);
  const [qrUrl, setQrUrl] = useState(null);
  const [loading, setLoading] = useState(false);
  const [priceItem, setPriceItem] = useState(null);
  const [priceInput, setPriceInput] = useState("");
  const [showBill, setShowBill] = useState(false);
  const [showClear, setShowClear] = useState(false);

  const fetchCart = useCallback(async () => {
    try {
      const { data } = await axios.get(`${API}/cart`);
      setCart(data.cart || {});
      setTotal(data.total || 0);
    } catch (_) {}
  }, []);

  useEffect(() => {
    fetchCart();
    const id = setInterval(fetchCart, 2500);
    return () => clearInterval(id);
  }, [fetchCart]);

  useEffect(() => {
    if (!priceItem) {
      const zero = Object.entries(cart).find(([, i]) => i.price === 0);
      if (zero) { setPriceItem(zero[0]); setPriceInput(""); }
    }
  }, [cart, priceItem]);

  const removeItem = async (key) => {
    try { await axios.delete(`${API}/remove/${key}`); fetchCart(); } catch (_) {}
  };

  const clearAll = async () => {
    try { await axios.post(`${API}/clear`); setCart({}); setTotal(0); setShowClear(false); } catch (_) {}
  };

  const savePrice = async () => {
    const price = parseFloat(priceInput);
    if (isNaN(price) || price < 0) return alert("Enter a valid price");
    try {
      await axios.post(`${API}/update_price`, { key: priceItem, price });
      setPriceItem(null); setPriceInput(""); fetchCart();
    } catch (_) {}
  };

  const handleCheckout = () => {
    if (Object.values(cart).some(i => i.price === 0)) return alert("Set prices for all items first");
    setShowBill(true);
  };

  const confirmCheckout = async () => {
    setShowBill(false); setLoading(true);
    try {
      const { data } = await axios.post(`${API}/checkout`);
      setQrUrl(data.qr_image); setCart({}); setTotal(0);
    } catch (_) {
      alert("Checkout failed. Please retry.");
    } finally { setLoading(false); }
  };

  const items = Object.entries(cart);

  return (
    <div style={S.root}>
      <div style={S.header}>
        <span style={{ fontSize: 22 }}>🛒</span>
        <h1 style={S.headerTitle}>My Cart</h1>
        <span style={{ fontSize: 13, opacity: 0.6 }}>Hi, {user}</span>
        {items.length > 0 && <span style={S.badge}>{items.length}</span>}
        {items.length > 0 && <button style={S.clearBtn} onClick={() => setShowClear(true)}>Clear All</button>}
      </div>

      <div style={S.container}>
        {items.length === 0 ? (
          <p style={S.emptyMsg}>Your cart is empty.<br />Items will appear here<br />as they are scanned.</p>
        ) : (
          <>
            {items.map(([key, item]) => (
              <div key={key} style={S.card}>
                <span style={{ fontSize: 20 }}>{FRUITS.has(key) ? "🍓" : "📦"}</span>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <p style={S.itemName}>{item.name}</p>
                  {item.weight && <p style={S.itemMeta}>{item.weight} kg</p>}
                </div>
                {item.price === 0
                  ? <span style={S.priceZero} onClick={() => { setPriceItem(key); setPriceInput(""); }}>Set price</span>
                  : <span style={S.price}>Rs.{item.price}</span>
                }
                <button style={S.removeBtn} onClick={() => removeItem(key)}>✕</button>
              </div>
            ))}
            <div style={S.divider} />
            <div style={S.summaryBox}>
              <p style={{ margin: "0 0 10px", fontWeight: 700, fontSize: 14, opacity: 0.8 }}>Bill Summary</p>
              {items.map(([key, item]) => (
                <div key={key} style={S.summaryRow}>
                  <span style={{ opacity: 0.8 }}>{item.name}</span>
                  <span>Rs.{item.price}</span>
                </div>
              ))}
              <div style={S.summaryTotal}><span>Total</span><span>Rs.{total}</span></div>
            </div>
          </>
        )}
      </div>

      {items.length > 0 && (
        <div style={S.totalBar}>
          <span style={S.totalLabel}>Rs.{total}</span>
          <button style={S.checkoutBtn} onClick={handleCheckout} disabled={loading}>
            {loading ? "Processing..." : "Pay via UPI"}
          </button>
        </div>
      )}

      {showClear && (
        <div style={S.overlay}>
          <div style={S.modal}>
            <h3 style={S.modalTitle}>Clear All Items?</h3>
            <p style={{ opacity: 0.6, fontSize: 14 }}>Removes all {items.length} items from your cart.</p>
            <button style={S.redBtn} onClick={clearAll}>Yes, Clear All</button>
            <button style={S.cancelBtn} onClick={() => setShowClear(false)}>Cancel</button>
          </div>
        </div>
      )}

      {priceItem && cart[priceItem] && (
        <div style={S.overlay}>
          <div style={S.modal}>
            <h3 style={S.modalTitle}>Enter Price</h3>
            <p style={{ opacity: 0.65, fontSize: 14, margin: 0 }}>{cart[priceItem]?.name}</p>
            <input style={S.modalInput} type="number" placeholder="Price in Rs." value={priceInput}
              onChange={e => setPriceInput(e.target.value)} autoFocus />
            <button style={S.saveBtn} onClick={savePrice}>Save Price</button>
            <p style={S.skipText} onClick={() => setPriceItem(null)}>Skip for now</p>
          </div>
        </div>
      )}

      {showBill && (
        <div style={S.overlay}>
          <div style={S.modal}>
            <h3 style={S.modalTitle}>Confirm Order</h3>
            {items.map(([key, item]) => (
              <div key={key} style={{ ...S.summaryRow, fontSize: 13 }}>
                <span style={{ opacity: 0.8 }}>{item.name}</span>
                <span>Rs.{item.price}</span>
              </div>
            ))}
            <div style={{ ...S.summaryTotal, fontSize: 16, marginBottom: 4 }}>
              <span>Total</span><span>Rs.{total}</span>
            </div>
            <button style={S.saveBtn} onClick={confirmCheckout}>Confirm and Pay</button>
            <button style={S.cancelBtn} onClick={() => setShowBill(false)}>Go Back</button>
          </div>
        </div>
      )}

      {qrUrl && (
        <div style={S.overlay} onClick={() => { setQrUrl(null); onLogout(); }}>
          <div style={S.modal} onClick={e => e.stopPropagation()}>
            <h2 style={S.modalTitle}>Scan to Pay</h2>
            <p style={{ opacity: 0.6, fontSize: 13, margin: "0 0 14px" }}>Open any UPI app and scan</p>
            <img src={qrUrl} alt="UPI QR" style={{ width: 200, borderRadius: 10 }} />
            <p style={S.skipText}>Tap outside to finish and logout</p>
          </div>
        </div>
      )}
    </div>
  );
}

export default function App() {
  const [user, setUser] = useState(null);

  if (!isMobile()) return <TrolleyScreen />;
  if (!user) return <LoginScreen onLogin={setUser} />;
  return <CartApp user={user} onLogout={() => setUser(null)} />;
}