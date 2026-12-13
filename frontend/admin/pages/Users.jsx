import { useEffect, useMemo, useState } from 'react';
import {
  Eye,
  LoaderCircle,
  Mail,
  ShieldCheck,
  Trash2,
  UserCheck,
  UserPlus,
  UserX,
  Users as UsersIcon,
  X,
} from 'lucide-react';
import {
  AccountPill,
  Avatar,
  ConfirmDialog,
  Drawer,
  EmptyState,
  Field,
  InfoBanner,
  Modal,
  Pagination,
  SearchInput,
  StatusPill,
  TableSkeleton,
  Thumb,
} from '../components/ui.jsx';
import {
  displayName,
  formatDate,
  formatDateTime,
  formatPrice,
} from '../utils.js';

const PAGE_SIZE = 10;
const EMPTY_FORM = { username: '', email: '', password: '' };

export default function Users({
  users,
  posts,
  me,
  loading,
  onCreateUser,
  onDeleteUser,
  onSetUserActive,
  onOpenListing,
}) {
  const [query, setQuery] = useState('');
  const [status, setStatus] = useState('all');
  const [sort, setSort] = useState('newest');
  const [page, setPage] = useState(1);
  const [selectedId, setSelectedId] = useState(null);
  const [createOpen, setCreateOpen] = useState(false);
  const [form, setForm] = useState(EMPTY_FORM);
  const [formError, setFormError] = useState('');
  const [saving, setSaving] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);
  const [statusBusyId, setStatusBusyId] = useState(null);

  useEffect(() => {
    setPage(1);
  }, [query, status, sort]);

  const listingCount = useMemo(() => {
    const counts = new Map();
    posts.forEach((post) => counts.set(post.owner, (counts.get(post.owner) || 0) + 1));
    return counts;
  }, [posts]);

  const activeCount = users.filter((user) => user.is_active).length;
  const inactiveCount = users.length - activeCount;

  const filtered = useMemo(() => {
    const needle = query.trim().toLowerCase();
    const result = users.filter((user) => {
      if (status === 'active' && !user.is_active) return false;
      if (status === 'inactive' && user.is_active) return false;
      if (!needle) return true;
      return [user.username, user.email, user.first_name, user.last_name]
        .join(' ')
        .toLowerCase()
        .includes(needle);
    });

    return result.sort((a, b) => {
      if (sort === 'oldest') return new Date(a.date_joined || 0) - new Date(b.date_joined || 0);
      if (sort === 'name') return displayName(a).localeCompare(displayName(b));
      return new Date(b.date_joined || 0) - new Date(a.date_joined || 0);
    });
  }, [users, query, status, sort]);

  const pageCount = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  useEffect(() => {
    if (page > pageCount) setPage(pageCount);
  }, [page, pageCount]);

  const paged = filtered.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);
  const selected = users.find((user) => user.id === selectedId) || null;
  const selectedListings = selected ? posts.filter((post) => post.owner === selected.id) : [];
  const withListings = users.filter((user) => listingCount.get(user.id)).length;

  function openCreate() {
    setForm(EMPTY_FORM);
    setFormError('');
    setCreateOpen(true);
  }

  async function submitCreate(event) {
    event.preventDefault();
    if (!form.username.trim()) {
      setFormError('A username is required.');
      return;
    }
    if (form.password.length < 8) {
      setFormError('Use at least 8 characters for the password.');
      return;
    }
    setSaving(true);
    setFormError('');
    const created = await onCreateUser({
      username: form.username.trim(),
      email: form.email.trim(),
      password: form.password,
    });
    setSaving(false);
    if (created) setCreateOpen(false);
  }

  async function confirmDelete() {
    if (!deleteTarget) return;
    setDeleting(true);
    const deleted = await onDeleteUser(deleteTarget);
    setDeleting(false);
    if (deleted) {
      if (selectedId === deleteTarget.id) setSelectedId(null);
      setDeleteTarget(null);
    }
  }

  async function toggleActive(user) {
    setStatusBusyId(user.id);
    await onSetUserActive(user, !user.is_active);
    setStatusBusyId(null);
  }

  return (
    <div className="page-stack">
      <div className="page-head">
        <div>
          <span className="eyebrow">PEOPLE</span>
          <p className="page-sub">Manage seller accounts and see what each person has listed.</p>
        </div>
        <div className="page-head-actions">
          {me.is_superuser ? (
            <button type="button" className="btn btn-primary" onClick={openCreate}>
              <UserPlus size={15} />
              Add user
            </button>
          ) : null}
        </div>
      </div>

      {!me.is_superuser ? (
        <InfoBanner icon={ShieldCheck}>
          You can review accounts and switch them between active and inactive. Creating and
          deleting users requires a superuser account.
        </InfoBanner>
      ) : null}

      <div className="mini-stats">
        <div>
          <b>{users.length}</b>
          <span>Total sellers</span>
        </div>
        <div>
          <b>{activeCount}</b>
          <span>Active accounts</span>
        </div>
        <div>
          <b>{inactiveCount}</b>
          <span>Awaiting activation</span>
        </div>
        <div>
          <b>{withListings}</b>
          <span>With listings</span>
        </div>
      </div>

      <div className="toolbar">
        <SearchInput value={query} onChange={setQuery} placeholder="Search by name, username, or email…" />

        <div className="segmented" role="group" aria-label="Filter by account status">
          {[
            { id: 'all', label: 'All', count: users.length },
            { id: 'active', label: 'Active', count: activeCount },
            { id: 'inactive', label: 'Inactive', count: inactiveCount },
          ].map((item) => (
            <button
              type="button"
              key={item.id}
              className={status === item.id ? 'active' : ''}
              onClick={() => setStatus(item.id)}
            >
              {item.label}
              <em>{item.count}</em>
            </button>
          ))}
        </div>

        <select
          className="select"
          value={sort}
          onChange={(event) => setSort(event.target.value)}
          aria-label="Sort users"
        >
          <option value="newest">Newest first</option>
          <option value="oldest">Oldest first</option>
          <option value="name">Name A–Z</option>
        </select>
        {query || status !== 'all' ? (
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={() => {
              setQuery('');
              setStatus('all');
            }}
          >
            <X size={14} />
            Clear
          </button>
        ) : null}
      </div>

      <div className="panel table-panel">
        {loading && !users.length ? (
          <TableSkeleton rows={6} />
        ) : filtered.length === 0 ? (
          <EmptyState
            icon={UsersIcon}
            title={
              query
                ? 'No matching sellers'
                : status === 'inactive'
                  ? 'No inactive accounts'
                  : status === 'active'
                    ? 'No active accounts'
                    : 'No sellers yet'
            }
            description={
              query
                ? 'Try a different name, username, or email.'
                : status === 'inactive'
                  ? 'Every account currently has access.'
                  : status === 'active'
                    ? 'New signups need to be activated before they can sign in.'
                    : 'Accounts created through the storefront will appear here.'
            }
          >
            {query ? (
              <button type="button" className="btn btn-ghost btn-sm" onClick={() => setQuery('')}>
                Clear search
              </button>
            ) : null}
          </EmptyState>
        ) : (
          <>
            <div className="table-scroll">
              <table className="table">
                <thead>
                  <tr>
                    <th>Seller</th>
                    <th>Status</th>
                    <th className="hide-sm">Email</th>
                    <th>Listings</th>
                    <th className="hide-sm">Joined</th>
                    <th className="actions-cell">
                      <span className="sr-only">Actions</span>
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {paged.map((user) => {
                    const count = listingCount.get(user.id) || 0;
                    return (
                      <tr className="clickable" key={user.id} onClick={() => setSelectedId(user.id)}>
                        <td>
                          <div className="table-user">
                            <Avatar name={displayName(user)} size="sm" />
                            <div>
                              <b>{displayName(user)}</b>
                              <span>@{user.username}</span>
                            </div>
                          </div>
                        </td>
                        <td>
                          <AccountPill active={user.is_active} />
                        </td>
                        <td className="hide-sm">
                          {user.email ? (
                            <span className="email-cell">
                              <Mail size={13} />
                              {user.email}
                            </span>
                          ) : (
                            <span className="muted-text">No email</span>
                          )}
                        </td>
                        <td>
                          <span className="count-chip">{count}</span>
                        </td>
                        <td className="hide-sm">{formatDate(user.date_joined)}</td>
                        <td className="actions-cell" onClick={(event) => event.stopPropagation()}>
                          <button
                            type="button"
                            className={`icon-btn ${user.is_active ? 'warn' : 'approve'}`}
                            title={user.is_active ? 'Deactivate account' : 'Activate account'}
                            aria-label={user.is_active ? 'Deactivate account' : 'Activate account'}
                            onClick={() => toggleActive(user)}
                            disabled={statusBusyId === user.id}
                          >
                            {statusBusyId === user.id ? (
                              <LoaderCircle size={16} className="spin" />
                            ) : user.is_active ? (
                              <UserX size={16} />
                            ) : (
                              <UserCheck size={16} />
                            )}
                          </button>
                          <button
                            type="button"
                            className="icon-btn"
                            title="View seller"
                            onClick={() => setSelectedId(user.id)}
                          >
                            <Eye size={16} />
                          </button>
                          {me.is_superuser ? (
                            <button
                              type="button"
                              className="icon-btn danger"
                              title="Delete seller"
                              onClick={() => setDeleteTarget(user)}
                            >
                              <Trash2 size={16} />
                            </button>
                          ) : null}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
            <Pagination
              page={page}
              pageCount={pageCount}
              total={filtered.length}
              pageSize={PAGE_SIZE}
              onChange={setPage}
            />
          </>
        )}
      </div>

      <Drawer
        open={Boolean(selected)}
        onClose={() => setSelectedId(null)}
        title="Seller details"
        footer={
          selected ? (
            <>
              <button
                type="button"
                className="btn btn-ghost"
                onClick={() => toggleActive(selected)}
                disabled={statusBusyId === selected.id}
              >
                {statusBusyId === selected.id ? (
                  <LoaderCircle size={15} className="spin" />
                ) : selected.is_active ? (
                  <UserX size={15} />
                ) : (
                  <UserCheck size={15} />
                )}
                {selected.is_active ? 'Deactivate' : 'Activate'}
              </button>
              {me.is_superuser ? (
                <button type="button" className="btn btn-ghost" onClick={() => setDeleteTarget(selected)}>
                  <Trash2 size={15} />
                  Delete user
                </button>
              ) : null}
              <button type="button" className="btn btn-primary" onClick={() => setSelectedId(null)}>
                Close
              </button>
            </>
          ) : null
        }
      >
        {selected ? (
          <>
            <div className="profile-card">
              <Avatar name={displayName(selected)} size="lg" />
              <div>
                <h2>{displayName(selected)}</h2>
                <span>@{selected.username}</span>
              </div>
            </div>

            <dl className="detail-list">
              <div>
                <dt>Email</dt>
                <dd>{selected.email || 'No email on file'}</dd>
              </div>
              <div>
                <dt>Status</dt>
                <dd>
                  <AccountPill active={selected.is_active} />
                </dd>
              </div>
              <div>
                <dt>Account ID</dt>
                <dd>#{selected.id}</dd>
              </div>
              <div>
                <dt>Joined</dt>
                <dd>{formatDate(selected.date_joined)}</dd>
              </div>
              <div>
                <dt>Last login</dt>
                <dd>{formatDateTime(selected.last_login)}</dd>
              </div>
            </dl>

            <div className="drawer-section-head">
              <h4>Listings</h4>
              <span className="count-chip">{selectedListings.length}</span>
            </div>

            {selectedListings.length === 0 ? (
              <p className="muted-text drawer-empty">This seller has not published any listings yet.</p>
            ) : (
              <div className="drawer-list">
                {selectedListings.map((post) => (
                  <button
                    type="button"
                    className="drawer-listing"
                    key={post.id}
                    onClick={() => {
                      onOpenListing(post.id);
                      setSelectedId(null);
                    }}
                  >
                    <Thumb src={post.image} alt={post.title} size="sm" />
                    <div>
                      <b>{post.title}</b>
                      <span>{formatPrice(post.price)} toman</span>
                    </div>
                    <StatusPill approved={post.is_approved} />
                  </button>
                ))}
              </div>
            )}
          </>
        ) : null}
      </Drawer>

      <Modal
        open={createOpen}
        onClose={() => (saving ? null : setCreateOpen(false))}
        title="Add a seller"
        subtitle="Create an active seller account. The person can sign in right away."
        footer={
          <>
            <button
              type="button"
              className="btn btn-ghost"
              onClick={() => setCreateOpen(false)}
              disabled={saving}
            >
              Cancel
            </button>
            <button type="submit" form="create-user-form" className="btn btn-primary" disabled={saving}>
              <UserPlus size={15} />
              {saving ? 'Creating…' : 'Create account'}
            </button>
          </>
        }
      >
        <form id="create-user-form" className="form-stack" onSubmit={submitCreate}>
          <Field label="Username">
            <input
              value={form.username}
              onChange={(event) => setForm({ ...form, username: event.target.value })}
              autoComplete="off"
              required
            />
          </Field>
          <Field label="Email" hint="Optional, but useful for contacting the seller.">
            <input
              type="email"
              value={form.email}
              onChange={(event) => setForm({ ...form, email: event.target.value })}
              autoComplete="off"
            />
          </Field>
          <Field label="Temporary password" hint="At least 8 characters. Share it with the seller securely.">
            <input
              type="password"
              value={form.password}
              onChange={(event) => setForm({ ...form, password: event.target.value })}
              autoComplete="new-password"
              minLength={8}
              required
            />
          </Field>
          {formError ? <p className="form-inline-error">{formError}</p> : null}
        </form>
      </Modal>

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete this seller?"
        description={
          deleteTarget
            ? `@${deleteTarget.username} and their ${listingCount.get(deleteTarget.id) || 0} listing(s) will be permanently removed. This cannot be undone.`
            : ''
        }
        confirmLabel="Delete seller"
        busy={deleting}
        onCancel={() => setDeleteTarget(null)}
        onConfirm={confirmDelete}
      />
    </div>
  );
}
