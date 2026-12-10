
import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import {
  Activity,
  HeartPulse,
  X,
  Eye,
  EyeOff,
  UserRound,
  LockKeyhole,
  ShieldCheck,
} from "lucide-react";
import { login } from "../api/auth";

interface LoginModalProps {
  onClose: () => void;
  onSuccess: () => void;
}

function LoginModal({ onClose, onSuccess }: LoginModalProps) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const navigate = useNavigate();

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError("");
    setLoading(true);

    try {
      await login({ username, password });
      onSuccess();
      navigate("/dashboard");
    } catch (err: unknown) {
      const message =
        typeof err === "object" && err !== null && "response" in err
          ? (err as {
              response?: {
                data?: { non_field_errors?: string[] };
              };
            }).response?.data?.non_field_errors?.[0]
          : undefined;

      setError(message || "Login failed. Check your username and password.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <motion.div
      className="auth-overlay"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      onClick={onClose}
    >
      <video
        className="auth-background-video"
        src="/medivision-login-bg.mp4"
        autoPlay
        muted
        loop
        playsInline
        aria-hidden="true"
      />

      <div className="auth-background-shade" />

      <motion.section
        className="auth-shell"
        role="dialog"
        aria-modal="true"
        aria-labelledby="auth-title"
        initial={{ opacity: 0, y: 35, scale: 0.96 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        exit={{ opacity: 0, y: 25, scale: 0.97 }}
        transition={{ duration: 0.45, ease: "easeOut" }}
        onClick={(event) => event.stopPropagation()}
      >
        <button
          type="button"
          className="auth-close-icon"
          onClick={onClose}
          aria-label="Close login"
        >
          <X size={19} />
        </button>

        <div className="auth-visual">
          <div className="auth-visual-top">
            <div className="auth-brand-icon">
              <HeartPulse size={25} />
            </div>
            <span>MediVision AI</span>
          </div>

          <div className="auth-visual-content">
            <div className="auth-live-label">
              <span className="auth-live-dot" />
              INTELLIGENT HEALTHCARE SYSTEM
            </div>

            <h1>
              Smarter Care.
              <br />
              <span>Safer Hospitals.</span>
            </h1>

            <p>
              An intelligent hospital platform bringing patient safety,
              medical imaging and hospital operations together.
            </p>

            <div className="auth-feature-list">
              <div>
                <Activity size={18} />
                <span>Real-time Patient Intelligence</span>
              </div>
              <div>
                <ShieldCheck size={18} />
                <span>Advanced Healthcare Monitoring</span>
              </div>
            </div>
          </div>

          <div className="auth-visual-footer">
            <span>INTELLIGENT VISION</span>
            <span className="auth-footer-line" />
            <span>SAFER HEALTHCARE</span>
          </div>
        </div>

        <div className="auth-form-panel">
          <div className="auth-form-heading">
            <span className="auth-eyebrow">SECURE ACCESS</span>
            <h2 id="auth-title">Welcome back</h2>
            <p>Sign in to access your hospital intelligence workspace.</p>
          </div>

          <form className="auth-form" onSubmit={handleSubmit}>
            <div className="auth-field">
              <label htmlFor="login-username">Username</label>
              <div className="auth-input-wrap">
                <UserRound size={18} />
                <input
                  id="login-username"
                  type="text"
                  value={username}
                  onChange={(event) => setUsername(event.target.value)}
                  placeholder="Enter your username"
                  autoComplete="username"
                  required
                />
              </div>
            </div>

            <div className="auth-field">
              <label htmlFor="login-password">Password</label>
              <div className="auth-input-wrap">
                <LockKeyhole size={18} />
                <input
                  id="login-password"
                  type={showPassword ? "text" : "password"}
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  placeholder="Enter your password"
                  autoComplete="current-password"
                  required
                />
                <button
                  type="button"
                  className="auth-password-toggle"
                  onClick={() => setShowPassword((value) => !value)}
                  aria-label={showPassword ? "Hide password" : "Show password"}
                >
                  {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                </button>
              </div>
            </div>

            {error && (
              <div className="auth-error" role="alert">
                {error}
              </div>
            )}

            <button
              type="submit"
              className="button-primary auth-submit"
              disabled={loading}
            >
              {loading ? "Signing in..." : "Sign in to MediVision"}
            </button>
          </form>

          <div className="auth-security-note">
            <ShieldCheck size={16} />
            <span>Protected hospital workspace</span>
          </div>

          <div className="auth-form-footer">
            © MediVision AI · Intelligent Vision. Safer Healthcare.
          </div>
        </div>
      </motion.section>
    </motion.div>
  );
}

export default LoginModal;
