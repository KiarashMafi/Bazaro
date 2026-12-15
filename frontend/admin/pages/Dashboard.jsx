import { useMemo, useState } from 'react';
import {
  ArrowRight,
  Check,
  Clock3,
  Inbox,
  Package,
  Tags,
  Users,
} from 'lucide-react';
import { Avatar, EmptyState, Skeleton, StatusPill, Thumb } from '../components/ui.jsx';
import {
  categoryFor,
  displayName,
  formatDate,
  formatPrice,
  ownerFor,
  timeAgo,
} from '../utils.js';

function StatCard({ icon: Icon, label, value, hint, tone = 'orange', loading }) {
  return (
    <article className={`stat-card ${tone}`}>
      <span className="stat-icon">
        <Icon size={17} />
      </span>
      {loading ? <Skeleton width={54} height={27} radius={7} /> : <strong className="stat-value">{value}</strong>}
      <span className="stat-label">{label}</span>
      <span className="stat-hint">{hint}</span>
    </article>
  );
}

export default function Dashboard({ data, stats, me, loading, onApprove, onOpenListing, goTo }) {
  const [busyId, setBusyId] = useState(null);
  const posts = data.posts || [];
  const users = data.users || [];
  const categories = data.categories || [];

  const pending = useMemo(
    () =>
      posts
        .filter((post) => !post.is_approved)
        .sort((a, b) => new Date(b.date_posted || 0) - new Date(a.date_posted || 0)),
    [posts],
  );

  const approvedCount = stats?.posts?.approved ?? posts.filter((post) => post.is_approved).length;
  const pendingCount = stats?.posts?.pending ?? pending.length;
  const totalPosts = stats?.posts?.total ?? posts.length;
  const sellersCount = stats?.users?.total ?? users.length;
  const withListings = stats?.users?.with_listings ?? new Set(posts.map((post) => post.owner)).size;
  const categoryCount = stats?.categories?.total ?? categories.length;

  const breakdown = useMemo(() => {
    const source = stats?.categories?.breakdown?.length
      ? stats.categories.breakdown
      : categories.map((category) => ({
          ...category,
          post_count: posts.filter((post) => post.category === category.id).length,
        }));
    return [...source].sort((a, b) => b.post_count - a.post_count || a.title.localeCompare(b.title));
  }, [stats, categories, posts]);

  const maxCategory = Math.max(1, ...breakdown.map((row) => row.post_count));
  const emptyCategories = breakdown.filter((row) => !row.post_count).length;
  const recentPosts = posts.slice(0, 5);
  const recentSellers = useMemo(
    () =>
      [...users]
        .sort((a, b) => new Date(b.date_joined || 0) - new Date(a.date_joined || 0))
        .slice(0, 4),
    [users],
  );
  const firstName = me.first_name || me.username;
  const bootLoading = loading && posts.length === 0 && users.length === 0 && categories.length === 0 && !stats;

  async function approve(post) {
    setBusyId(post.id);
    await onApprove(post);
    setBusyId(null);
  }

  return (
    <div className="page-stack">
      <section className="welcome-card">
        <div>
          <span className="eyebrow">TODAY AT BAZARO</span>
          <h2>Good to see you, {firstName}.</h2>
          <p>
            {bootLoading
              ? 'Loading the latest marketplace activity…'
              : pendingCount
                ? `You have ${pendingCount} listing${pendingCount === 1 ? '' : 's'} waiting for review.`
                : 'Everything is reviewed. The marketplace is up to date.'}
          </p>
        </div>
        <button type="button" className="btn btn-primary" onClick={() => goTo('listings')}>
          {pendingCount ? 'Review listings' : 'Browse listings'}
          <ArrowRight size={16} />
        </button>
      </section>

      <section className="stat-grid">
        <StatCard
          icon={Package}
          label="Total listings"
          value={totalPosts}
          hint={`${approvedCount} live on the storefront`}
          loading={loading && !posts.length}
        />
        <StatCard
          icon={Clock3}
          label="Pending review"
          value={pendingCount}
          hint={pendingCount ? 'Needs your attention' : 'All caught up'}
          tone="amber"
          loading={loading && !posts.length}
        />
        <StatCard
          icon={Users}
          label="Sellers"
          value={sellersCount}
          hint={`${withListings} with at least one listing`}
          tone="green"
          loading={loading && !posts.length}
        />
        <StatCard
          icon={Tags}
          label="Categories"
          value={categoryCount}
          hint={emptyCategories ? `${emptyCategories} still empty` : 'All categories in use'}
          tone="brown"
          loading={loading && !posts.length}
        />
      </section>

      <section className="dash-grid">
        <div className="panel">
          <header className="panel-head">
            <div>
              <h3>Awaiting approval</h3>
              <p>Newest submissions from sellers</p>
            </div>
            <span className="count-pill">{pendingCount}</span>
          </header>

          {loading && !posts.length ? (
            <div className="pending-list">
              {Array.from({ length: 4 }).map((_, index) => (
                <div className="pending-item" key={index}>
                  <Skeleton width={46} height={46} radius={9} />
                  <div style={{ flex: 1 }}>
                    <Skeleton width="46%" height={12} />
                    <Skeleton width="30%" height={10} />
                  </div>
                  <Skeleton width={82} height={29} radius={9} />
                </div>
              ))}
            </div>
          ) : pending.length === 0 ? (
            <EmptyState
              icon={Inbox}
              title="Nothing waiting"
              description="New listings will appear here as sellers submit them. You are all caught up."
            />
          ) : (
            <div className="pending-list">
              {pending.slice(0, 5).map((post) => {
                const owner = ownerFor(post, users);
                return (
                  <div className="pending-item" key={post.id}>
                    <Thumb src={post.image} alt={post.title} />
                    <div className="pending-info">
                      <button type="button" className="pending-title" onClick={() => onOpenListing(post.id)}>
                        {post.title}
                      </button>
                      <span>
                        {categoryFor(post, categories)} · {owner ? displayName(owner) : 'Marketplace team'} ·{' '}
                        {timeAgo(post.date_posted)}
                      </span>
                    </div>
                    <button
                      type="button"
                      className="btn btn-sm btn-approve"
                      onClick={() => approve(post)}
                      disabled={busyId === post.id}
                    >
                      <Check size={14} />
                      Approve
                    </button>
                  </div>
                );
              })}
            </div>
          )}

          {pending.length > 5 ? (
            <button type="button" className="panel-link" onClick={() => goTo('listings')}>
              View all {pending.length} pending <ArrowRight size={14} />
            </button>
          ) : null}
        </div>

        <div className="panel">
          <header className="panel-head">
            <div>
              <h3>Listings by category</h3>
              <p>How the catalog is distributed</p>
            </div>
          </header>

          {bootLoading ? (
            <div className="bar-list">
              {Array.from({ length: 5 }).map((_, index) => (
                <div className="bar-row" key={index}>
                  <div className="bar-meta">
                    <Skeleton width="42%" height={12} />
                    <Skeleton width={24} height={11} />
                  </div>
                  <Skeleton width="100%" height={7} radius={999} />
                </div>
              ))}
            </div>
          ) : breakdown.length === 0 ? (
            <EmptyState
              icon={Tags}
              title="No categories yet"
              description="Create a category to start organizing the marketplace."
            />
          ) : (
            <div className="bar-list">
              {breakdown.map((row) => (
                <div className="bar-row" key={row.id}>
                  <div className="bar-meta">
                    <span>{row.title}</span>
                    <b>{row.post_count}</b>
                  </div>
                  <div className="bar-track">
                    <span
                      className="bar-fill"
                      style={{ width: `${Math.max(row.post_count ? 6 : 0, (row.post_count / maxCategory) * 100)}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </section>

      <section className="dash-grid equal">
        <div className="panel">
          <header className="panel-head">
            <div>
              <h3>Recent listings</h3>
              <p>The latest activity in the catalog</p>
            </div>
            <button type="button" className="link-btn" onClick={() => goTo('listings')}>
              View all <ArrowRight size={13} />
            </button>
          </header>

          {bootLoading ? (
            <div className="pending-list">
              {Array.from({ length: 4 }).map((_, index) => (
                <div className="pending-item" key={index}>
                  <Skeleton width={40} height={40} radius={9} />
                  <div style={{ flex: 1 }}>
                    <Skeleton width="45%" height={12} />
                    <Skeleton width="28%" height={10} />
                  </div>
                  <Skeleton width={72} height={22} radius={999} />
                </div>
              ))}
            </div>
          ) : recentPosts.length === 0 ? (
            <EmptyState
              icon={Package}
              title="No listings yet"
              description="Listings published by sellers will show up here."
            />
          ) : (
            <div className="table-scroll">
              <table className="table table-compact">
                <thead>
                  <tr>
                    <th>Listing</th>
                    <th>Price</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {recentPosts.map((post) => (
                    <tr key={post.id} className="clickable" onClick={() => onOpenListing(post.id)}>
                      <td>
                        <div className="table-listing">
                          <Thumb src={post.image} alt={post.title} size="sm" />
                          <div>
                            <b>{post.title}</b>
                            <span>{categoryFor(post, categories)}</span>
                          </div>
                        </div>
                      </td>
                      <td className="price-cell">
                        {formatPrice(post.price)} <small>toman</small>
                      </td>
                      <td>
                        <StatusPill approved={post.is_approved} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <div className="panel">
          <header className="panel-head">
            <div>
              <h3>Newest sellers</h3>
              <p>People who recently joined Bazaro</p>
            </div>
            <button type="button" className="link-btn" onClick={() => goTo('users')}>
              View all <ArrowRight size={13} />
            </button>
          </header>

          {bootLoading ? (
            <div className="seller-list">
              {Array.from({ length: 4 }).map((_, index) => (
                <div className="seller-row" key={index}>
                  <Skeleton width={38} height={38} radius={999} />
                  <div style={{ flex: 1 }}>
                    <Skeleton width="40%" height={12} />
                    <Skeleton width="55%" height={10} />
                  </div>
                  <Skeleton width={60} height={11} />
                </div>
              ))}
            </div>
          ) : recentSellers.length === 0 ? (
            <EmptyState
              icon={Users}
              title="No sellers yet"
              description="New accounts will appear here once people sign up."
            />
          ) : (
            <div className="seller-list">
              {recentSellers.map((user) => {
                const count = posts.filter((post) => post.owner === user.id).length;
                return (
                  <button type="button" className="seller-row" key={user.id} onClick={() => goTo('users')}>
                    <Avatar name={displayName(user)} />
                    <div>
                      <b>{displayName(user)}</b>
                      <span>
                        @{user.username} · joined {formatDate(user.date_joined)}
                      </span>
                    </div>
                    <em>
                      {count} listing{count === 1 ? '' : 's'}
                    </em>
                  </button>
                );
              })}
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
