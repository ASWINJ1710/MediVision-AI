
import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import {
  Activity,
  ArrowDown,
  ArrowRight,
  ArrowUpRight,
  Brain,
  Check,
  CheckCircle2,
  HeartPulse,
  Hospital,
  LogIn,
  LogOut,
  Menu,
  Shield,
  ShieldCheck,
  Sparkles,
  Upload,
  Users,
  X,
  Zap,
} from "lucide-react";

import { getPlatformInfo, type PlatformInfo } from "./api/platform";
import { isAuthenticated, logout } from "./api/auth";
import LoginModal from "./components/LoginModal";
import "./App.css";

const divisions = [
  {
    number: "01",
    title: "Patient Safety",
    highlight: "Intelligence",
    description:
      "AI-powered monitoring designed to support patient safety, mobility awareness and continuous observation.",
    icon: ShieldCheck,
    color: "blue",
    features: [
      "Patient Fall Detection",
      "Bed Occupancy Monitoring",
      "Patient Activity Monitoring",
      "Patient Wandering Detection",
      "Patient Posture and Movement Analysis",
    ],
  },
  {
    number: "02",
    title: "Medical Imaging",
    highlight: "Intelligence",
    description:
      "Computer vision and deep learning tools for assisting medical image analysis and visualization.",
    icon: Brain,
    color: "violet",
    features: [
      "Chest X-ray Abnormality Classification",
      "Brain Tumor Segmentation",
      "Bone Fracture Detection",
    ],
  },
  {
    number: "03",
    title: "Hospital Operations",
    highlight: "Intelligence",
    description:
      "Visual monitoring solutions for hospital environments, operational awareness and restricted areas.",
    icon: Hospital,
    color: "cyan",
    features: [
      "Crowd and Queue Management",
      "Fire and Smoke Detection",
      "Restricted-Area Intrusion Detection",
    ],
  },
  {
    number: "04",
    title: "Casualty",
    highlight: "Intelligence",
    description:
      "Centralized casualty resource visibility and management for essential emergency department operations.",
    icon: HeartPulse,
    color: "rose",
    features: [
      "Queue Management",
      "Wheelchair Availability",
      "Blood Availability in Casualty",
      "Ambulance Availability",
    ],
  },
];

const workflow = [
  {
    number: "01",
    title: "Upload",
    description: "Upload hospital videos or medical images for analysis.",
    icon: Upload,
  },
  {
    number: "02",
    title: "AI Analysis",
    description: "AI models process the submitted media and identify relevant patterns.",
    icon: Brain,
  },
  {
    number: "03",
    title: "Insights",
    description: "View structured results, visualizations and analysis summaries.",
    icon: Activity,
  },
  {
    number: "04",
    title: "Monitor",
    description: "Access organized information through the hospital intelligence workspace.",
    icon: ShieldCheck,
  },
];

const technologies = [
  { name: "React + TypeScript", detail: "Interactive frontend", icon: Zap },
  { name: "Django REST", detail: "Backend API architecture", icon: Hospital },
  { name: "PyTorch + YOLO", detail: "AI and deep learning", icon: Brain },
  { name: "OpenCV", detail: "Computer vision processing", icon: Activity },
  { name: "SQLite / PostgreSQL", detail: "Structured data storage", icon: Users },
  { name: "Framer Motion", detail: "Smooth interface animations", icon: Sparkles },
];

function App() {
  const [platform, setPlatform] = useState<PlatformInfo | null>(null);
  const [error, setError] = useState("");
  const [menuOpen, setMenuOpen] = useState(false);
  const [loginOpen, setLoginOpen] = useState(false);
  const [authenticated, setAuthenticated] = useState(isAuthenticated);

  useEffect(() => {
    let active = true;

    getPlatformInfo()
      .then((data) => {
        if (active) {
          setPlatform(data);
          setError("");
        }
      })
      .catch(() => {
        if (active) {
          setError("Backend connection unavailable");
        }
      });

    return () => {
      active = false;
    };
  }, []);

  const closeMenu = () => setMenuOpen(false);

  const handleLoginSuccess = () => {
    setAuthenticated(true);
    setLoginOpen(false);
  };

  const handleLogout = () => {
    logout();
    setAuthenticated(false);
    setLoginOpen(false);
  };

  return (
    <main className="site-shell">
      <div className="ambient ambient-one" />
      <div className="ambient ambient-two" />

      <header className="navbar">
        <a href="#home" className="brand" onClick={closeMenu}>
          <div className="brand-mark">
            <HeartPulse size={23} />
          </div>
          <div className="brand-copy">
            MediVision <span className="brand-ai">AI</span>
            <small>SMART HOSPITAL INTELLIGENCE</small>
          </div>
        </a>

        <nav className={`nav-links ${menuOpen ? "nav-open" : ""}`}>
          <a href="#home" onClick={closeMenu}>Home</a>
          <a href="#divisions" onClick={closeMenu}>Divisions</a>
          <a href="#workflow" onClick={closeMenu}>Workflow</a>
          <a href="#technology" onClick={closeMenu}>Technology</a>
        </nav>

        <div className="nav-actions">
          {authenticated ? (
            <button
              type="button"
              className="button-secondary nav-cta"
              onClick={handleLogout}
            >
              Logout <LogOut size={16} />
            </button>
          ) : (
            <button
              type="button"
              className="button-secondary nav-cta"
              onClick={() => setLoginOpen(true)}
            >
              Sign in <LogIn size={16} />
            </button>
          )}

          <a href="#divisions" className="button-primary nav-cta">
            Explore Platform <ArrowUpRight size={16} />
          </a>
        </div>

        <button
          className="mobile-menu"
          onClick={() => setMenuOpen((value) => !value)}
          aria-label={menuOpen ? "Close navigation" : "Open navigation"}
          aria-expanded={menuOpen}
        >
          {menuOpen ? <X size={22} /> : <Menu size={22} />}
        </button>
      </header>

      <section className="hero-section" id="home">
        <motion.div
          className="hero-content"
          initial={{ opacity: 0, y: 25 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.7 }}
        >
          <div className="eyebrow">
            <span className="status-dot" />
            INTELLIGENT HEALTHCARE TECHNOLOGY
          </div>

          <h1>
            Intelligent Vision.
            <br />
            <span className="gradient-text">Safer Healthcare.</span>
          </h1>

          <p className="hero-description">
            A unified smart hospital intelligence platform combining computer
            vision, deep learning and operational intelligence to support
            safer and more informed healthcare environments.
          </p>

          <div className="hero-actions">
            <a href="#divisions" className="button-primary">
              Explore Divisions <ArrowRight size={17} />
            </a>
            <a href="#workflow" className="button-secondary">
              Discover How It Works <ArrowDown size={15} />
            </a>
          </div>

          <div className="hero-trust">
            <div className="trust-item">
              <CheckCircle2 size={15} />
              AI-powered analysis
            </div>
            <div className="trust-item">
              <CheckCircle2 size={15} />
              Four intelligence divisions
            </div>
            <div className="trust-item">
              <CheckCircle2 size={15} />
              Unified platform
            </div>
          </div>

          <div className="backend-indicator">
            <span className={`status-dot ${error ? "offline-dot" : ""}`} />
            <span>
              {platform
                ? "BACKEND CONNECTED"
                : error
                  ? "BACKEND OFFLINE"
                  : "CONNECTING TO BACKEND"}
            </span>
            <span className="backend-version">
              {platform ? `v${platform.version}` : ""}
            </span>
          </div>
        </motion.div>

        <motion.div
          className="hero-visual"
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.9, delay: 0.2 }}
        >
          <div className="visual-orbit orbit-one" />
          <div className="visual-orbit orbit-two" />

          <div className="visual-core">
            <div className="core-glow" />
            <HeartPulse className="core-icon" size={65} strokeWidth={1.4} />
            <div className="core-label">MEDIVISION AI</div>
            <div className="core-subtitle">HOSPITAL INTELLIGENCE</div>
          </div>

          <div className="floating-card card-safety">
            <div className="float-icon blue-icon">
              <Shield size={19} />
            </div>
            <div>
              <strong>Patient Safety</strong>
              <small>Intelligent monitoring</small>
            </div>
            <span className="mini-indicator" />
          </div>

          <div className="floating-card card-imaging">
            <div className="float-icon violet-icon">
              <Brain size={19} />
            </div>
            <div>
              <strong>Medical Imaging</strong>
              <small>AI-assisted analysis</small>
            </div>
            <span className="mini-indicator" />
          </div>

          <div className="floating-card card-operations">
            <div className="float-icon cyan-icon">
              <Hospital size={19} />
            </div>
            <div>
              <strong>Hospital Operations</strong>
              <small>Operational intelligence</small>
            </div>
            <span className="mini-indicator" />
          </div>

          <div className="visual-caption">
            <span className="caption-line" />
            CONNECTED HEALTHCARE INTELLIGENCE
            <span className="caption-line" />
          </div>
        </motion.div>

        <div className="scroll-indicator">
          SCROLL TO EXPLORE
          <ArrowDown size={14} />
        </div>
      </section>

      <section className="stats-strip">
        <div className="stat-item">
          <span className="stat-value">04</span>
          <span className="stat-label">Intelligence Divisions</span>
        </div>
        <div className="stat-divider" />
        <div className="stat-item">
          <span className="stat-value">15</span>
          <span className="stat-label">Planned AI and Management Features</span>
        </div>
        <div className="stat-divider" />
        <div className="stat-item">
          <span className="stat-value">01</span>
          <span className="stat-label">Unified Platform</span>
        </div>
        <div className="stat-divider" />
        <div className="stat-item">
          <span className="stat-value">AI</span>
          <span className="stat-label">Powered Intelligence</span>
        </div>
      </section>

      <section className="divisions-section section-padding" id="divisions">
        <div className="section-heading">
          <div className="eyebrow">
            <span className="status-dot" />
            THE INTELLIGENCE ECOSYSTEM
          </div>
          <h2>
            Four divisions.
            <br />
            <span className="gradient-text">One intelligent platform.</span>
          </h2>
          <p>
            Explore the four core divisions of MediVision AI, each designed
            to address a distinct area of hospital intelligence.
          </p>
        </div>

        <div className="division-grid">
          {divisions.map((division, index) => {
            const Icon = division.icon;

            return (
              <motion.article
                className={`division-card ${division.color}`}
                key={division.number}
                initial={{ opacity: 0, y: 25 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, amount: 0.15 }}
                transition={{ duration: 0.5, delay: index * 0.08 }}
              >
                <div className="division-top">
                  <span className="division-number">{division.number}</span>
                  <div className="division-icon">
                    <Icon size={24} />
                  </div>
                </div>

                <h3>
                  {division.title}
                  <br />
                  <span>{division.highlight}</span>
                </h3>

                <p className="division-description">
                  {division.description}
                </p>

                <div className="feature-count">
                  <Activity size={14} />
                  {division.features.length} FEATURES
                </div>

                <ul className="feature-list">
                  {division.features.map((feature) => (
                    <li key={feature}>
                      <Check size={14} />
                      <span>{feature}</span>
                    </li>
                  ))}
                </ul>

                <a href="#workflow" className="division-link">
                  Explore division <ArrowUpRight size={15} />
                </a>
              </motion.article>
            );
          })}
        </div>
      </section>

      <section className="workflow-section section-padding" id="workflow">
        <div className="section-heading">
          <div className="eyebrow">
            <span className="status-dot" />
            PLATFORM WORKFLOW
          </div>
          <h2>
            From uploaded media
            <br />
            <span className="gradient-text">to useful insights.</span>
          </h2>
          <p>
            A straightforward workflow connects uploaded media, AI processing
            and organized results in one platform.
          </p>
        </div>

        <div className="workflow-grid">
          {workflow.map((step, index) => {
            const Icon = step.icon;

            return (
              <motion.article
                className="workflow-card"
                key={step.number}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ duration: 0.45, delay: index * 0.1 }}
              >
                <div className="workflow-top">
                  <span>{step.number}</span>
                  <div className="workflow-icon">
                    <Icon size={21} />
                  </div>
                </div>
                <h3>{step.title}</h3>
                <p>{step.description}</p>
                {index < workflow.length - 1 && (
                  <div className="workflow-arrow">
                    <ArrowRight size={14} />
                  </div>
                )}
              </motion.article>
            );
          })}
        </div>

        <div className="workflow-note">
          <ShieldCheck size={17} />
          Designed as a decision-support platform. AI outputs require
          appropriate clinical review and validation.
        </div>
      </section>

      <section className="technology-section section-padding" id="technology">
        <div className="technology-content">
          <div className="eyebrow">
            <span className="status-dot" />
            TECHNOLOGY FOUNDATION
          </div>
          <h2>
            Built with
            <br />
            <span className="gradient-text">modern technology.</span>
          </h2>
          <p>
            A modular architecture combining a responsive web interface,
            scalable APIs, computer vision and deep learning components.
          </p>
        </div>

        <div className="technology-grid">
          {technologies.map((technology) => {
            const Icon = technology.icon;

            return (
              <div className="technology-card" key={technology.name}>
                <div className="technology-icon">
                  <Icon size={21} />
                </div>
                <div>
                  <strong>{technology.name}</strong>
                  <small>{technology.detail}</small>
                </div>
              </div>
            );
          })}
        </div>
      </section>

      <section className="cta-section">
        <div className="cta-glow" />
        <div className="cta-content">
          <div className="eyebrow">
            <span className="status-dot" />
            THE FUTURE OF SMART HEALTHCARE
          </div>
          <h2>
            Bringing intelligence
            <br />
            closer to patient care.
          </h2>
          <p>
            Explore a unified approach to patient safety, medical imaging,
            hospital operations and casualty resource management.
          </p>
          <a href="#divisions" className="button-primary">
            Explore MediVision AI <ArrowUpRight size={17} />
          </a>
        </div>

        <div className="cta-emblem">
          <div className="emblem-ring" />
          <HeartPulse size={85} strokeWidth={1.2} />
        </div>
      </section>

      <footer className="footer">
        <p>
          <strong>MediVision AI</strong> · Intelligent Vision. Safer Healthcare.
        </p>
        <span className="footer-copy">
          © {new Date().getFullYear()} MediVision AI. Development platform.
        </span>
      </footer>

      {loginOpen && (
        <LoginModal
          onClose={() => setLoginOpen(false)}
          onSuccess={handleLoginSuccess}
        />
      )}
    </main>
  );
}

export default App;
