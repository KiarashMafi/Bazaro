import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  ExternalLink,
  LayoutDashboard,
  LoaderCircle,
  LogOut,
  Menu,
  Package,
  RefreshCw,
  Tags,
  Users as UsersIcon,
} from 'lucide-react';
import {
  api,
  clearSession,
  getErrorMessage,
  hasSession,
  saveSession,
  setUnauthorizedHandler,
} from './api.js';
import { Avatar, ErrorBanner, Toast } from './components/ui.jsx';
import { displayName } from './utils.js';
import Login from './pages/Login.jsx';
import Dashboard from './pages/Dashboard.jsx';
import Listings from './pages/Listings.jsx';
import Users from './pages/Users.jsx';
import Categories from './pages/Categories.jsx';

const NAV = [
  { id: 'overview', label: 'Overview', title: 'Overview', eyebrow: 'WORKSPACE', icon: LayoutDashboard },
  { id: 'listings', label: 'Listings', title: 'Listings', eyebrow: 'CATALOG', icon: Package },
  { id: 'users', label: 'Users', title: 'Users', eyebrow: 'PEOPLE', icon: UsersIcon },
  { id: 'categories', label: 'Categories', title: 'Categories', eyebrow: 'CATALOG', icon: Tags },
];

const EMPTY_DATA = { posts: [], users: [], categories: [], stats: null };

export default function App() {
  const [checking, setChecking] = useState(() => hasSession());
  const [me, setMe] = useState(null);
  const [loginNotice, setLoginNotice] = useState('');
  const [page, setPage] = useState('overview');
  const [navOpen, setNavOpen] = useState(false);
  const [data, setData] = useState(EMPTY_DATA);
  const [loading, setLoading] = useState(false);
  const [loadError, setLoadError] = useState('');
  const [toast, setToast] = useState(null);
  const [focusPostId, setFocusPostId] = useState(null);

  const notify = useCallback((message, tone = 'success') => {
    setToast({ id: Date.now(), message, tone });
  }, []);

  useEffect(() => {
    if (!toast) return undefined;
    const timer = setTimeout(() => setToast(null), 3800);
    return () => clearTimeout(timer);
  }, [toast]);

  useEffect(() => {
    setUnauthorizedHandler(() => {
      setMe(null);
      setData(EMPTY_DATA);
      setLoginNotice('Your session expired. Please sign in again.');
    });
  }, []);

  useEffect(() => {
    if (!hasSession()) {
      setChecking(false);
      return undefined;
    }

    let active = true;
    api('/adminpanel/me/')
      .then((profile) => {
        if (!active) return;
        if (profile.is_staff || profile.is_superuser) {
          setMe(profile);
        } else {
          clearSession();
          setLoginNotice('This account does not have admin access.');
        }
      })
      .catch(() => {
        if (!active) return;
        clearSession();
        setLoginNotice('Please sign in to continue.');
      })
      .finally(() => {
        if (active) setChecking(false);
      });

    return () => {
      active = false;
    };
  }, []);

  const loadData = useCallback(async ({ silent = false } = {}) => {
    if (!silent) setLoading(true);
    setLoadError('');
    try {
      const [posts, users, categories, stats] = await Promise.all([
        api('/adminpanel/manage/posts/'),
        api('/adminpanel/manage/users/'),
        api('/posts/cats/'),
        api('/adminpanel/stats/'),
      ]);
      const sortedPosts = [...(posts || [])].sort(
        (a, b) => new Date(b.date_posted || 0) - new Date(a.date_posted || 0),
      );
      setData({
        posts: sortedPosts,
        users: users || [],
        categories: categories || [],
        stats: stats || null,
      });
    } catch (error) {
      setLoadError(getErrorMessage(error));
    } finally {
      if (!silent) setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (me) loadData();
  }, [me, loadData]);

  const refreshStats = useCallback(async () => {
    try {
      const stats = await api('/adminpanel/stats/');
      setData((current) => ({ ...current, stats }));
    } catch {
      // The lists on screen are still valid; a stale aggregate is not worth an error toast.
    }
  }, []);

  const handleLogin = useCallback(async (username, password) => {
    const tokens = await api('/user/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password }),
      auth: false,
    });
    saveSession(tokens);

    try {
      const profile = await api('/adminpanel/me/');
      if (!profile.is_staff && !profile.is_superuser) {
        throw new Error('This account does not have admin access.');
      }
      setMe(profile);
      setLoginNotice('');
      setPage('overview');
    } catch (error) {
      clearSession();
      throw error;
    }
  }, []);

  const handleLogout = useCallback(() => {
    clearSession();
    setMe(null);
    setData(EMPTY_DATA);
    setPage('overview');
    setNavOpen(false);
    setLoginNotice('You have been signed out.');
  }, []);

  const setPostApproval = useCallback(
    async (post) => {
      const next = !post.is_approved;
      try {
        const updated = await api(`/adminpanel/manage/posts/${post.id}/`, {
          method: 'PATCH',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ is_approved: next }),
        });
        setData((current) => ({
          ...current,
          posts: current.posts.map((item) =>
            item.id === post.id ? { ...item, ...updated } : item,
          ),
        }));
        refreshStats();
        notify(next ? 'Listing approved and published.' : 'Listing moved back to pending.');
        return true;
      } catch (error) {
        notify(getErrorMessage(error), 'error');
        return false;
      }
    },
    [notify, refreshStats],
  );

  const deletePost = useCallback(
    async (post) => {
      try {
        await api(`/adminpanel/manage/posts/${post.id}/`, { method: 'DELETE' });
        setData((current) => ({
          ...current,
          posts: current.posts.filter((item) => item.id !== post.id),
        }));
        refreshStats();
        notify('Listing deleted.');
        return true;
      } catch (error) {
        notify(getErrorMessage(error), 'error');
        return false;
      }
    },
    [notify, refreshStats],
  );

  const createUser = useCallback(
    async (payload) => {
      try {
        await api('/adminpanel/manage/users/', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        });
        await loadData({ silent: true });
        notify(`User “${payload.username}” created.`);
        return true;
      } catch (error) {
        notify(getErrorMessage(error), 'error');
        return false;
      }
    },
    [loadData, notify],
  );

  const deleteUser = useCallback(
    async (user) => {
      try {
        await api(`/adminpanel/manage/users/${user.id}/`, { method: 'DELETE' });
        await loadData({ silent: true });
        notify('Seller account deleted.');
        return true;
      } catch (error) {
        notify(getErrorMessage(error), 'error');
        return false;
      }
    },
    [loadData, notify],
  );

  const setUserActive = useCallback(
    async (user, isActive) => {
      try {
        const updated = await api(`/adminpanel/manage/users/${user.id}/`, {
          method: 'PATCH',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ is_active: isActive }),
        });
        setData((current) => ({
          ...current,
          users: current.users.map((item) =>
            item.id === user.id ? { ...item, ...updated } : item,
          ),
        }));
        refreshStats();
        notify(
          isActive
            ? `@${user.username} can sign in again.`
            : `@${user.username} is now blocked from signing in.`,
        );
        return true;
      } catch (error) {
        notify(getErrorMessage(error), 'error');
        return false;
      }
    },
    [notify, refreshStats],
  );

  const createCategory = useCallback(
    async (title) => {
      try {
        const created = await api('/posts/cats/', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ title }),
        });
        setData((current) => ({
          ...current,
          categories: [...current.categories, created],
        }));
        refreshStats();
        notify(`Category “${created.title}” created.`);
        return true;
      } catch (error) {
        notify(getErrorMessage(error), 'error');
        return false;
      }
    },
    [notify, refreshStats],
  );

  const updateCategory = useCallback(
    async (category, title) => {
      try {
        const updated = await api(`/posts/cats/${category.id}/`, {
          method: 'PATCH',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ title }),
        });
        setData((current) => ({
          ...current,
          categories: current.categories.map((item) =>
            item.id === category.id ? { ...item, ...updated } : item,
          ),
        }));
        refreshStats();
        notify('Category updated.');
        return true;
      } catch (error) {
        notify(getErrorMessage(error), 'error');
        return false;
      }
    },
    [notify, refreshStats],
  );

  const deleteCategory = useCallback(
    async (category) => {
      try {
        await api(`/posts/cats/${category.id}/`, { method: 'DELETE' });
        setData((current) => ({
          ...current,
          categories: current.categories.filter((item) => item.id !== category.id),
        }));
        await loadData({ silent: true });
        notify('Category deleted.');
        return true;
      } catch (error) {
        notify(getErrorMessage(error), 'error');
        return false;
      }
    },
    [loadData, notify],
  );

  const goTo = useCallback((nextPage) => {
    setPage(nextPage);
    setNavOpen(false);
  }, []);

  const openListing = useCallback((id) => {
    setFocusPostId(id);
    setPage('listings');
    setNavOpen(false);
  }, []);

  const consumeFocus = useCallback(() => setFocusPostId(null), []);

  const pendingCount = data.posts.filter((post) => !post.is_approved).length;
  const activeNav = useMemo(() => NAV.find((item) => item.id === page) || NAV[0], [page]);
  const today = useMemo(
    () =>
      new Intl.DateTimeFormat(undefined, {
        weekday: 'short',
        month: 'short',
        day: 'numeric',
      }).format(new Date()),
    [],
  );

  if (checking) {
    return (
      <div className="boot-screen">
        <span className="brandmark">B</span>
        <LoaderCircle size={20} className="spin" />
        <p>Opening the console…</p>
      </div>
    );
  }

  if (!me) {
    return <Login onLogin={handleLogin} notice={loginNotice} />;
  }

  return (
    <div className="admin-shell">
      <aside className={`sidebar ${navOpen ? 'is-open' : ''}`}>
        <button type="button" className="sidebar-brand" onClick={() => goTo('overview')}>
          <span className="brandmark">B</span>
          <span>
            <b>Bazaro</b>
            <small>Admin console</small>
          </span>
        </button>

        <nav className="sidebar-nav" aria-label="Admin navigation">
          <span className="nav-label">Workspace</span>
          {NAV.map((item) => {
            const Icon = item.icon;
            const active = page === item.id;
            return (
              <button
                type="button"
                key={item.id}
                className={active ? 'active' : ''}
                onClick={() => goTo(item.id)}
                aria-current={active ? 'page' : undefined}
              >
                <Icon size={18} />
                <span>{item.label}</span>
                {item.id === 'listings' && pendingCount ? (
                  <em className="nav-badge">{pendingCount}</em>
                ) : null}
              </button>
            );
          })}
        </nav>

        <div className="sidebar-bottom">
          <a className="sidebar-link" href="/" target="_blank" rel="noreferrer">
            <ExternalLink size={15} />
            View storefront
          </a>

          <div className="sidebar-user">
            <Avatar name={displayName(me)} />
            <div>
              <b>{displayName(me)}</b>
              <span>@{me.username}</span>
            </div>
            <button type="button" onClick={handleLogout} title="Sign out" aria-label="Sign out">
              <LogOut size={16} />
            </button>
          </div>
        </div>
      </aside>

      {navOpen ? <div className="sidebar-scrim" onClick={() => setNavOpen(false)} /> : null}

      <div className="admin-main">
        <header className="topbar">
          <button
            type="button"
            className="menu-btn"
            onClick={() => setNavOpen(true)}
            aria-label="Open navigation"
          >
            <Menu size={20} />
          </button>

          <div className="topbar-title">
            <span className="eyebrow">{activeNav.eyebrow}</span>
            <h1>{activeNav.title}</h1>
          </div>

          <div className="topbar-actions">
            <span className="date-chip">{today}</span>
            <button
              type="button"
              className="icon-btn refresh-btn"
              onClick={() => loadData({ silent: true })}
              title="Refresh data"
              aria-label="Refresh data"
              disabled={loading}
            >
              <RefreshCw size={17} className={loading ? 'spin' : ''} />
            </button>
            <div className="topbar-user">
              <Avatar name={displayName(me)} size="sm" />
              <div>
                <b>{displayName(me)}</b>
                <span>{me.is_superuser ? 'Superuser' : 'Staff'}</span>
              </div>
            </div>
          </div>
        </header>

        <main className="content">
          {loadError ? (
            <div style={{ marginBottom: 18 }}>
              <ErrorBanner message={loadError} onRetry={() => loadData()} />
            </div>
          ) : null}

          {page === 'overview' ? (
            <Dashboard
              data={data}
              stats={data.stats}
              me={me}
              loading={loading}
              onApprove={setPostApproval}
              onOpenListing={openListing}
              goTo={goTo}
            />
          ) : null}

          {page === 'listings' ? (
            <Listings
              posts={data.posts}
              users={data.users}
              categories={data.categories}
              loading={loading}
              onSetApproval={setPostApproval}
              onDeletePost={deletePost}
              focusPostId={focusPostId}
              onFocusConsumed={consumeFocus}
              notify={notify}
            />
          ) : null}

          {page === 'users' ? (
            <Users
              users={data.users}
              posts={data.posts}
              me={me}
              loading={loading}
              onCreateUser={createUser}
              onDeleteUser={deleteUser}
              onSetUserActive={setUserActive}
              onOpenListing={openListing}
            />
          ) : null}

          {page === 'categories' ? (
            <Categories
              categories={data.categories}
              posts={data.posts}
              me={me}
              loading={loading}
              onCreateCategory={createCategory}
              onUpdateCategory={updateCategory}
              onDeleteCategory={deleteCategory}
            />
          ) : null}
        </main>

        <footer className="admin-foot">
          Bazaro Admin · Signed in as @{me.username} · {new Date().getFullYear()}
        </footer>
      </div>

      <Toast key={toast?.id} toast={toast} />
    </div>
  );
}
