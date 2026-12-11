
import { useEffect, useRef, useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Activity,
  BedDouble,
  Bell,
  Brain,
  CheckCheck,
  ChevronLeft,
  ChevronRight,
  Flame,
  HeartPulse,
  Hospital,
  LayoutDashboard,
  LogOut,
  Menu,
  ShieldCheck,
  ScanLine,
  Users,
  X,
  Cloud,
} from "lucide-react";

import { logout } from "../api/auth";
import {
  getHospitalOperationsAnalyses,
  type HospitalOperationsAnalysis,
} from "../api/hospitalOperations";

import "../pages/dashboard/dashboard.css";

interface DashboardNotification {
  id: string;
  type: "FIRE" | "SMOKE";
  trackingId: string;
  confidence: number;
  timestamp: string;
  analysisId: number;
  read: boolean;
}

const navigation = [
  {
    title: "WORKSPACE",
    items: [
      {
        label: "Overview",
        path: "/dashboard",
        icon: LayoutDashboard,
      },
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
        label: "Crowd & Queue Management",
        path: "/dashboard/hospital-operations/crowd-queue",
        icon: Users,
      },
      {
        label: "Fire & Smoke Detection",
        path: "/dashboard/hospital-operations/fire-smoke",
        icon: Flame,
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

  const [notifications, setNotifications] = useState<
    DashboardNotification[]
  >([]);

  const [notificationOpen, setNotificationOpen] = useState(false);

  const seenAlerts = useRef<Set<string>>(new Set());
  const initialLoadComplete = useRef(false);

  const navigate = useNavigate();

  const unreadCount = notifications.filter(
    (notification) => !notification.read
  ).length;

  useEffect(() => {
    let active = true;
    let polling = false;

    async function checkFireSmokeAlerts() {
      if (polling) return;

      polling = true;

      try {
        const analyses: HospitalOperationsAnalysis[] =
          await getHospitalOperationsAnalyses();

        if (!active) return;

        const fireAnalyses = analyses.filter(
          (analysis) =>
            analysis.feature === "fire_smoke" &&
            analysis.status === "completed"
        );

        const newNotifications: DashboardNotification[] = [];

        for (const analysis of fireAnalyses) {
          const alerts = analysis.result?.alerts || [];

          alerts.forEach((alert: any, index: number) => {
            const alertId = String(
              alert.event_id ||
                alert.tracking_id ||
                `event-${index}`
            );

            const uniqueKey = `${analysis.id}-${alertId}`;

            if (seenAlerts.current.has(uniqueKey)) return;

            seenAlerts.current.add(uniqueKey);

            if (!initialLoadComplete.current) return;

            const type =
              String(alert.type).toUpperCase() === "FIRE"
                ? "FIRE"
                : "SMOKE";

            const notification: DashboardNotification = {
              id: uniqueKey,
              type,
              trackingId: alert.tracking_id || "Unknown",
              confidence: Number(alert.confidence || 0),
              timestamp: alert.timestamp || analysis.created_at,
              analysisId: analysis.id,
              read: false,
            };

            newNotifications.push(notification);

            if (
              "Notification" in window &&
              window.Notification.permission === "granted"
            ) {
              new window.Notification(
                type === "FIRE"
                  ? "CRITICAL: Fire Detected!"
                  : "WARNING: Smoke Detected!",
                {
                  body: `Tracking ID: ${notification.trackingId} | Confidence: ${(notification.confidence * 100).toFixed(1)}%`,
                  tag: uniqueKey,
                }
              );
            }
          });
        }

        if (initialLoadComplete.current && newNotifications.length > 0) {
          setNotifications((previous) =>
            [...newNotifications, ...previous].slice(0, 50)
          );
        }

        initialLoadComplete.current = true;
      } catch (error) {
        console.error("Fire & Smoke notification check failed:", error);
      } finally {
        polling = false;
      }
    }

    checkFireSmokeAlerts();

    const interval = window.setInterval(
      checkFireSmokeAlerts,
      8000
    );

    return () => {
      active = false;
      window.clearInterval(interval);
    };
  }, []);

  const handleLogout = () => {
    logout();
    navigate("/");
  };

  const markAllRead = () => {
    setNotifications((previous) =>
      previous.map((notification) => ({
        ...notification,
        read: true,
      }))
    );
  };

  const enableDesktopNotifications = async () => {
    if (!("Notification" in window)) {
      alert("Your browser does not support desktop notifications.");
      return;
    }

    const permission = await window.Notification.requestPermission();

    if (permission === "granted") {
      new window.Notification("MediVision AI Notifications Enabled", {
        body: "You will receive Fire & Smoke detection alerts.",
      });
    }
  };

  const openNotification = (notification: DashboardNotification) => {
    setNotifications((previous) =>
      previous.map((item) =>
        item.id === notification.id
          ? { ...item, read: true }
          : item
      )
    );

    setNotificationOpen(false);

    navigate("/dashboard/hospital-operations/fire-smoke");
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

      <aside
        className={`dashboard-sidebar ${sidebarOpen ? "sidebar-open" : ""}`}
      >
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
                      item.path === "/dashboard/medical-imaging" ||
                      item.path === "/dashboard/hospital-operations"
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

            <div className="relative">
              <button
                className="topbar-icon-button relative"
                aria-label="Notifications"
                type="button"
                onClick={() =>
                  setNotificationOpen((previous) => !previous)
                }
              >
                <Bell size={19} />

                {unreadCount > 0 && (
                  <span className="absolute -right-1 -top-1 flex h-5 min-w-5 items-center justify-center rounded-full bg-red-500 px-1 text-[10px] font-bold text-white">
                    {unreadCount > 99 ? "99+" : unreadCount}
                  </span>
                )}
              </button>

              {notificationOpen && (
                <div className="absolute right-0 top-12 z-50 w-[340px] max-w-[90vw] overflow-hidden rounded-2xl border border-white/10 bg-[#111827] shadow-2xl">
                  <div className="flex items-center justify-between border-b border-white/10 p-4">
                    <div>
                      <h3 className="font-semibold text-white">
                        Notifications
                      </h3>
                      <p className="mt-1 text-xs text-gray-400">
                        {unreadCount} unread alert(s)
                      </p>
                    </div>

                    <button
                      onClick={markAllRead}
                      className="flex items-center gap-1 text-xs text-orange-400 hover:text-orange-300"
                    >
                      <CheckCheck size={14} />
                      Mark all read
                    </button>
                  </div>

                  <div className="max-h-[350px] overflow-y-auto">
                    {notifications.length === 0 ? (
                      <div className="px-5 py-10 text-center">
                        <Bell
                          size={28}
                          className="mx-auto mb-3 text-gray-500"
                        />
                        <p className="text-sm text-gray-300">
                          No notifications yet
                        </p>
                        <p className="mt-1 text-xs text-gray-500">
                          New Fire & Smoke alerts will appear here.
                        </p>
                      </div>
                    ) : (
                      notifications.map((notification) => (
                        <button
                          key={notification.id}
                          onClick={() => openNotification(notification)}
                          className={`flex w-full gap-3 border-b border-white/5 p-4 text-left transition hover:bg-white/5 ${
                            notification.read ? "opacity-60" : "bg-white/[0.03]"
                          }`}
                        >
                          <div
                            className={`mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-lg ${
                              notification.type === "FIRE"
                                ? "bg-red-500/15 text-red-400"
                                : "bg-orange-500/15 text-orange-400"
                            }`}
                          >
                            {notification.type === "FIRE" ? (
                              <Flame size={18} />
                            ) : (
                              <Cloud size={18} />
                            )}
                          </div>

                          <div className="min-w-0 flex-1">
                            <div className="flex items-center justify-between gap-2">
                              <p
                                className={`text-sm font-semibold ${
                                  notification.type === "FIRE"
                                    ? "text-red-400"
                                    : "text-orange-400"
                                }`}
                              >
                                {notification.type} DETECTED
                              </p>

                              {!notification.read && (
                                <span className="h-2 w-2 shrink-0 rounded-full bg-blue-400" />
                              )}
                            </div>

                            <p className="mt-1 text-xs text-gray-300">
                              ID: {notification.trackingId}
                            </p>

                            <p className="mt-1 text-xs text-gray-400">
                              Confidence:{" "}
                              {(notification.confidence * 100).toFixed(1)}%
                            </p>

                            <p className="mt-1 text-[11px] text-gray-500">
                              {notification.timestamp}
                            </p>
                          </div>
                        </button>
                      ))
                    )}
                  </div>

                  <div className="border-t border-white/10 p-3">
                    <button
                      onClick={enableDesktopNotifications}
                      className="w-full rounded-lg border border-white/10 bg-white/5 px-3 py-2 text-xs text-gray-300 transition hover:bg-white/10"
                    >
                      Enable Desktop Notifications
                    </button>
                  </div>
                </div>
              )}
            </div>

            <div className="topbar-user">
              <div className="topbar-avatar">MV</div>
              <div className="topbar-user-info">
                <strong>Administrator</strong>
                <small>Platform Access</small>
              </div>
            </div>
          </div>
        </header>

        <div
          className="dashboard-content"
          onClick={() => {
            if (notificationOpen) setNotificationOpen(false);
          }}
        >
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


