import { useState } from "react";

import {
    NavLink,
    Outlet,
    useNavigate,
} from "react-router-dom";

import {
    GraduationCap,
    LayoutDashboard,
    Users,
    UserCircle,
    LogOut,
    Menu,
    X,
    Wallet,
    Layers,
    FileText,
    ClipboardList,
    IndianRupee,
    CreditCard,
    ReceiptText
} from "lucide-react";

import { useAuth } from "../context/AuthContext";

export default function DashboardLayout() {
    const { user, logout } = useAuth();
    const navigate = useNavigate();

    const [menuOpen, setMenuOpen] = useState(false);
    const [busy, setBusy] = useState(false);

    // Existing workspace navigation
    const links = [
        {
            to: "/dashboard",
            label: "Dashboard",
            icon: LayoutDashboard,
        },
        ...(user?.role === "admin"
            ? [
                {
                    to: "/users",
                    label: "User Management",
                    icon: Users,
                },
            ]
            : []),
        {
            to: "/profile",
            label: "My Profile",
            icon: UserCircle,
        },
    ];

    // Fee Management navigation
    const feeNavigation = [
        {
            label: "Fee Overview",
            path: "/fees",
            icon: Wallet,
            roles: ["admin", "accountant"],
        },
        {
            label: "Fee Categories",
            path: "/fees/categories",
            icon: Layers,
            roles: ["admin", "accountant"],
        },
        {
            label: "Fee Structures",
            path: "/fees/structures",
            icon: FileText,
            roles: ["admin", "accountant"],
        },
        {
            label: "Student Allocations",
            path: "/fees/allocations",
            icon: ClipboardList,
            roles: ["admin", "accountant"],
        },
        {
            label: "My Fees",
            path: "/my-fees",
            icon: IndianRupee,
            roles: ["student"],
        },
        {
            label: "Payments",
            path: "/payments",
            icon: CreditCard,
            roles: ["admin", "accountant"],
        },
        {
            label: "My Payments",
            path: "/my-payments",
            icon: ReceiptText,
            roles: ["student"],
        },
        {
            label: "Receipts",
            path: "/receipts",
            icon: ReceiptText,
            roles: ["admin", "accountant"],
        },

        {
            label: "My Receipts",
            path: "/my-receipts",
            icon: ReceiptText,
            roles: ["student"],
        },
        {
            label: "Scholarships",
            path: "/scholarships",
            icon: GraduationCap,
            roles: ["admin", "accountant"],
        },
        {
            label: "My Scholarships",
            path: "/my-scholarships",
            icon: GraduationCap,
            roles: ["student"],
        },
    ];

    const visibleFeeNavigation = feeNavigation.filter(
        (item) => item.roles.includes(user?.role)
    );

    async function handleLogout() {
        setBusy(true);

        try {
            await logout();
        } catch {
            // Local authentication is cleared by AuthContext.
        } finally {
            navigate("/login", { replace: true });
        }
    }

    if (!user) return null;

    return (
        <div className="min-h-screen bg-slate-100">

            {menuOpen && (
                <button
                    aria-label="Close navigation"
                    className="fixed inset-0 bg-black/40 z-30 lg:hidden"
                    onClick={() => setMenuOpen(false)}
                />
            )}

            {/* Sidebar */}

            <aside
                className={`fixed inset-y-0 left-0 z-40 w-64
                    bg-slate-900 text-white flex flex-col
                    transition-transform lg:translate-x-0
                    ${menuOpen
                        ? "translate-x-0"
                        : "-translate-x-full"
                    }`}
            >
                <div className="p-6 border-b border-slate-700">
                    <div className="flex items-center gap-3">

                        <GraduationCap
                            size={32}
                            className="text-teal-400"
                        />

                        <div>
                            <h1 className="font-bold text-lg">
                                EduFinance
                            </h1>

                            <p className="text-xs text-slate-400">
                                ERP Workspace
                            </p>
                        </div>

                        <button
                            className="lg:hidden ml-auto"
                            onClick={() => setMenuOpen(false)}
                            aria-label="Close menu"
                        >
                            <X />
                        </button>

                    </div>
                </div>

                {/* Navigation */}

                <nav className="flex-1 overflow-y-auto p-4 space-y-2">

                    <p className="text-xs text-slate-400 px-3 mb-4">
                        WORKSPACE
                    </p>

                    {/* Existing Navigation Links */}

                    {links.map(({ to, label, icon: Icon }) => (
                        <NavLink
                            key={to}
                            to={to}
                            onClick={() => setMenuOpen(false)}
                            className={({ isActive }) =>
                                `flex items-center gap-3 rounded-lg p-3 ${isActive
                                    ? "bg-teal-700 text-white"
                                    : "text-slate-300 hover:bg-slate-800"
                                }`
                            }
                        >
                            <Icon size={19} />
                            {label}
                        </NavLink>
                    ))}

                    {/* Fee Management Navigation */}

                    {visibleFeeNavigation.length > 0 && (
                        <div className="mt-6">

                            <p className="mb-3 px-3 text-xs font-semibold uppercase tracking-wider text-slate-400">
                                Fee Management
                            </p>

                            {visibleFeeNavigation.map((item) => {
                                const Icon = item.icon;

                                return (
                                    <NavLink
                                        key={item.path}
                                        to={item.path}
                                        end={item.path === "/fees"}
                                        onClick={() => setMenuOpen(false)}
                                        className={({ isActive }) =>
                                            `mb-1 flex items-center gap-3 rounded-lg p-3 text-sm transition-colors ${isActive
                                                ? "bg-teal-700 text-white"
                                                : "text-slate-300 hover:bg-slate-800"
                                            }`
                                        }
                                    >
                                        <Icon size={19} />
                                        <span>{item.label}</span>
                                    </NavLink>
                                );
                            })}

                        </div>
                    )}

                </nav>

                {/* User Information and Logout */}

                <div className="p-4 border-t border-slate-700">

                    <p className="font-medium truncate">
                        {user.name}
                    </p>

                    <p className="text-sm text-slate-400 capitalize">
                        {user.role}
                    </p>

                    <button
                        onClick={handleLogout}
                        disabled={busy}
                        className="mt-4 flex items-center gap-3
                            p-3 w-full rounded-lg
                            hover:bg-slate-800 text-slate-300
                            disabled:opacity-50"
                    >
                        <LogOut size={19} />

                        {busy ? "Signing out..." : "Sign out"}
                    </button>

                </div>
            </aside>

            {/* Main Workspace */}

            <div className="lg:ml-64">

                <header
                    className="bg-white border-b border-slate-200
                        flex items-center justify-between
                        px-5 py-4"
                >
                    <div className="flex items-center gap-3">

                        <button
                            className="lg:hidden"
                            onClick={() => setMenuOpen(true)}
                            aria-label="Open menu"
                        >
                            <Menu />
                        </button>

                        <span className="font-semibold capitalize">
                            {user.role} Workspace
                        </span>

                    </div>

                    <div className="flex items-center gap-3">

                        <span className="hidden sm:block text-sm">
                            {user.name}
                        </span>

                        <div
                            className="w-10 h-10 rounded-full
                                bg-teal-100 text-teal-800
                                grid place-items-center font-bold"
                        >
                            {user.name.charAt(0).toUpperCase()}
                        </div>

                    </div>
                </header>

                <main className="p-5 lg:p-8">
                    <Outlet />
                </main>

            </div>
        </div>
    );
}