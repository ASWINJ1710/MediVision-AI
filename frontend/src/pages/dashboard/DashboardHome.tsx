
import { motion } from "framer-motion";
import {
  Activity,
  ArrowUpRight,
  Brain,
  Clock3,
  HeartPulse,
  Hospital,
  ShieldCheck,
  Video,
  Image,
  ClipboardList,
  Ambulance,
} from "lucide-react";
import { Link } from "react-router-dom";

const divisions = [
  {
    number: "01",
    title: "Patient Safety Intelligence",
    description: "Patient monitoring, mobility and safety analysis.",
    features: 5,
    path: "/dashboard/patient-safety",
    icon: ShieldCheck,
    color: "blue",
  },
  {
    number: "02",
    title: "Medical Imaging Intelligence",
    description: "AI-assisted medical image analysis.",
    features: 3,
    path: "/dashboard/medical-imaging",
    icon: Brain,
    color: "violet",
  },
  {
    number: "03",
    title: "Hospital Operations Intelligence",
    description: "Hospital environment and operational monitoring.",
    features: 3,
    path: "/dashboard/hospital-operations",
    icon: Hospital,
    color: "cyan",
  },
  {
    number: "04",
    title: "Casualty Intelligence",
    description: "Emergency department resources and management.",
    features: 4,
    path: "/dashboard/casualty",
    icon: HeartPulse,
    color: "rose",
  },
];

const metrics = [
  {
    label: "Intelligence Divisions",
    value: "04",
    description: "Core platform divisions",
    icon: Brain,
    color: "blue",
  },
  {
    label: "Platform Features",
    value: "15",
    description: "Planned capabilities",
    icon: Activity,
    color: "violet",
  },
  {
    label: "Analysis Modules",
    value: "11",
    description: "Video and image workflows",
    icon: Video,
    color: "cyan",
  },
  {
    label: "Management Modules",
    value: "04",
    description: "Casualty resource workflows",
    icon: ClipboardList,
    color: "rose",
  },
];

const activities = [
  {
    title: "Patient Safety",
    description: "Video analysis module",
    icon: Video,
    status: "Ready for integration",
  },
  {
    title: "Medical Imaging",
    description: "Image analysis module",
    icon: Image,
    status: "Ready for integration",
  },
  {
    title: "Hospital Operations",
    description: "Video analysis module",
    icon: Hospital,
    status: "Ready for integration",
  },
  {
    title: "Casualty Intelligence",
    description: "Resource management APIs",
    icon: Ambulance,
    status: "API foundation available",
  },
];

function DashboardHome() {
  return (
    <div className="dashboard-home">
      <motion.section
        className="dashboard-welcome"
        initial={{ opacity: 0, y: 15 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
      >
        <div>
          <div className="dashboard-eyebrow">
            <span className="status-dot" />
            INTELLIGENCE WORKSPACE
          </div>

          <h1>
            Hospital Intelligence
            <br />
            <span>Overview</span>
          </h1>

          <p>
            A centralized workspace for patient safety, medical imaging,
            hospital operations and casualty intelligence.
          </p>
        </div>

        <div className="welcome-decoration">
          <div className="welcome-decoration-ring" />
          <HeartPulse size={70} strokeWidth={1.2} />
        </div>
      </motion.section>

      <section className="dashboard-metrics">
        {metrics.map((metric, index) => {
          const Icon = metric.icon;

          return (
            <motion.article
              className={`dashboard-metric ${metric.color}`}
              key={metric.label}
              initial={{ opacity: 0, y: 15 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.4, delay: index * 0.08 }}
            >
              <div className="metric-top">
                <div className="metric-icon">
                  <Icon size={21} />
                </div>
                <ArrowUpRight size={17} className="metric-arrow" />
              </div>

              <strong className="metric-value">{metric.value}</strong>
              <span className="metric-label">{metric.label}</span>
              <small>{metric.description}</small>
            </motion.article>
          );
        })}
      </section>

      <section className="dashboard-section">
        <div className="dashboard-section-heading">
          <div>
            <span className="dashboard-section-kicker">PLATFORM STRUCTURE</span>
            <h2>Intelligence Divisions</h2>
            <p>Explore the four core areas of MediVision AI.</p>
          </div>
          <span className="section-count">04 DIVISIONS</span>
        </div>

        <div className="dashboard-division-grid">
          {divisions.map((division, index) => {
            const Icon = division.icon;

            return (
              <motion.article
                className={`dashboard-division-card ${division.color}`}
                key={division.number}
                initial={{ opacity: 0, y: 15 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.4, delay: index * 0.08 }}
              >
                <div className="dashboard-division-top">
                  <span>{division.number}</span>
                  <div className="dashboard-division-icon">
                    <Icon size={23} />
                  </div>
                </div>

                <h3>{division.title}</h3>
                <p>{division.description}</p>

                <div className="dashboard-division-bottom">
                  <span>{division.features} FEATURES</span>
                  <Link to={division.path} aria-label={`Open ${division.title}`}>
                    <ArrowUpRight size={18} />
                  </Link>
                </div>
              </motion.article>
            );
          })}
        </div>
      </section>

      <section className="dashboard-bottom-grid">
        <div className="dashboard-panel">
          <div className="panel-heading">
            <div>
              <span className="dashboard-section-kicker">SYSTEM MODULES</span>
              <h2>Integration Overview</h2>
            </div>
            <Activity size={20} />
          </div>

          <div className="integration-list">
            {activities.map((activity) => {
              const Icon = activity.icon;

              return (
                <div className="integration-item" key={activity.title}>
                  <div className="integration-icon">
                    <Icon size={18} />
                  </div>

                  <div className="integration-copy">
                    <strong>{activity.title}</strong>
                    <small>{activity.description}</small>
                  </div>

                  <span className="integration-status">
                    {activity.status}
                  </span>
                </div>
              );
            })}
          </div>
        </div>

        <div className="dashboard-panel platform-panel">
          <div className="panel-heading">
            <div>
              <span className="dashboard-section-kicker">PLATFORM STATUS</span>
              <h2>System Information</h2>
            </div>
            <ShieldCheck size={20} />
          </div>

          <div className="platform-status-main">
            <span className="status-dot" />
            <div>
              <strong>Backend foundation available</strong>
              <small>Django REST API architecture</small>
            </div>
          </div>

          <div className="platform-info-row">
            <span>Frontend</span>
            <strong>React + TypeScript</strong>
          </div>

          <div className="platform-info-row">
            <span>Backend</span>
            <strong>Django REST Framework</strong>
          </div>

          <div className="platform-info-row">
            <span>Database</span>
            <strong>SQLite</strong>
          </div>

          <div className="platform-info-row">
            <span>Authentication</span>
            <strong>Token-based</strong>
          </div>

          <div className="platform-note">
            <Clock3 size={15} />
            AI inference modules are pending integration and validation.
          </div>
        </div>
      </section>
    </div>
  );
}

export default DashboardHome;
