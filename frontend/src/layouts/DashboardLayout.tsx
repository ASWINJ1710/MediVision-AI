
import { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Activity,
  BedDouble,
  Bell,
  Brain,
  ChevronLeft,
  ChevronRight,
  HeartPulse,
  Hospital,
  LayoutDashboard,
  LogOut,
  Menu,
  ShieldCheck,
  ScanLine,
  X,
} from "lucide-react";
import { logout } from "../api/auth";
import "../pages/dashboard/dashboard.css";

const navigation = [
  {
    title: "WORKSPACE",
    items: [
      { label: "Overview", path: "/dashboard", icon: LayoutDashboard },
    ],
  },
  {
    title: "INTELLIGENCE DIVISIONS",
    items: [
      {
        label: "Patient Safety",
        path: "/dashboard/patient-safety",
        icon: ShieldCheck,
      },
      {
        label: "Bed Occupancy",
        path: "/dashboard/patient-safety/bed-occupancy",
        icon: BedDouble,
      },
      {
        label: "Activity Monitoring",
        path: "/dashboard/patient-safety/activity-monitoring",
        icon: Activity,
      },
      {
        label: "Wandering Detection",
        path: "/dashboard/patient-safety/wandering-detection",
        icon: ShieldCheck,
      },
      {
        label: "Chest X-ray Classification",
        path: "/dashboard/medical-imaging",
        icon: Brain,
      },
      {
        label: "Brain Tumor Segmentation",
        path: "/dashboard/medical-imaging/brain-tumor",
        icon: Brain,
      },
      {
        label: "Bone Fracture Detection",
        path: "/dashboard/medical-imaging/bone-fracture",
        icon: ScanLine,
      },
      {
        label: "Hospital Operations",
        path: "/dashboard/hospital-operations",
        icon: Hospital,
      },
      {
        label: "Casualty Intelligence",
        path: "/dashboard/casualty",
        icon: HeartPulse,
      },
    ],
  },
];

function DashboardLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate("/");
  };

  return (
    <div className={`dashboard-shell ${collapsed ? "sidebar-collapsed" : ""}`}>
      {sidebarOpen && (
        <button
          className="sidebar-backdrop"
          onClick={() => setSidebarOpen(false)}
          aria-label="Close sidebar"
        />
      )}

      <aside className={`dashboard-sidebar ${sidebarOpen ? "sidebar-open" : ""}`}>
        <div className="sidebar-brand">
          <div className="sidebar-brand-icon">
            <HeartPulse size={23} />
          </div>

          {!collapsed && (
            <div className="sidebar-brand-copy">
              <strong>
                MediVision <span>AI</span>
              </strong>
              <small>HOSPITAL INTELLIGENCE</small>
            </div>
          )}

          <button
            className="sidebar-mobile-close"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close navigation"
          >
            <X size={19} />
          </button>
        </div>

        <div className="sidebar-divider" />

        <nav className="sidebar-navigation">
          {navigation.map((group) => (
            <div className="sidebar-group" key={group.title}>
              {!collapsed && (
                <p className="sidebar-group-title">{group.title}</p>
              )}

              {group.items.map((item) => {
                const Icon = item.icon;

                return (
                  <NavLink
                    key={item.path}
                    to={item.path}
                    end={
                      item.path === "/dashboard" ||
                      item.path === "/dashboard/patient-safety" ||
                      item.path === "/dashboard/medical-imaging"
                    }
                    className={({ isActive }) =>
                      `sidebar-link ${isActive ? "active" : ""}`
                    }
                    onClick={() => setSidebarOpen(false)}
                    title={collapsed ? item.label : undefined}
                  >
                    <Icon size={19} />
                    {!collapsed && <span>{item.label}</span>}
                  </NavLink>
                );
              })}
            </div>
          ))}
        </nav>

        <div className="sidebar-bottom">
          {!collapsed && (
            <div className="sidebar-status">
              <span className="status-dot" />
              <span>Platform Online</span>
            </div>
          )}

          <button className="sidebar-logout" onClick={handleLogout}>
            <LogOut size={18} />
            {!collapsed && <span>Sign out</span>}
          </button>
        </div>

        <button
          className="sidebar-collapse"
          onClick={() => setCollapsed((value) => !value)}
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {collapsed ? (
            <ChevronRight size={17} />
          ) : (
            <ChevronLeft size={17} />
          )}
        </button>
      </aside>

      <div className="dashboard-main">
        <header className="dashboard-topbar">
          <button
            className="dashboard-mobile-menu"
            onClick={() => setSidebarOpen(true)}
            aria-label="Open navigation"
          >
            <Menu size={22} />
          </button>

          <div className="topbar-heading">
            <span>MEDIVISION AI / WORKSPACE</span>
            <strong>Hospital Intelligence Center</strong>
          </div>

          <div className="topbar-actions">
            <div className="topbar-online">
              <span className="status-dot" />
              System Online
            </div>

            <button
              className="topbar-icon-button"
              aria-label="Notifications"
              type="button"
            >
              <Bell size={19} />
            </button>

            <div className="topbar-user">
              <div className="topbar-avatar">MV</div>
              <div className="topbar-user-info">
                <strong>Administrator</strong>
                <small>Platform Access</small>
              </div>
            </div>
          </div>
        </header>

        <div className="dashboard-content">
          <Outlet />
        </div>

        <footer className="dashboard-footer">
          <span>MediVision AI</span>
          <span>Intelligent Vision. Safer Healthcare.</span>
        </footer>
      </div>
    </div>
  );
}

export default DashboardLayout;

