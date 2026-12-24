import { useEffect, useMemo, useState } from 'react';
import {
  Check,
  Download,
  Eye,
  EyeOff,
  Package,
  RotateCcw,
  Trash2,
  X,
} from 'lucide-react';
import {
  ConfirmDialog,
  Drawer,
  EmptyState,
  Pagination,
  SearchInput,
  StatusPill,
  TableSkeleton,
  Thumb,
} from '../components/ui.jsx';
import {
  categoryFor,
  displayName,
  formatDate,
  formatDateTime,
  formatPrice,
  ownerFor,
  truncate,
} from '../utils.js';

const PAGE_SIZE = 10;

export default function Listings({
  posts,
  users,
  categories,
  loading,
  onSetApproval,
  onDeletePost,
  focusPostId,
  onFocusConsumed,
  total,
  hasMore,
  onLoadMore,
  loadingMore,
  notify,
}) {
  const [query, setQuery] = useState('');
  const [status, setStatus] = useState('all');
  const [category, setCategory] = useState('all');
  const [sort, setSort] = useState('newest');
  const [page, setPage] = useState(1);
  const [selectedId, setSelectedId] = useState(null);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [busyId, setBusyId] = useState(null);

  useEffect(() => {
    setPage(1);
  }, [query, status, category, sort]);

  useEffect(() => {
    if (focusPostId != null) {
      setSelectedId(focusPostId);
      onFocusConsumed?.();
    }
  }, [focusPostId, onFocusConsumed]);

  const counts = useMemo(
    () => ({
      all: posts.length,
      pending: posts.filter((post) => !post.is_approved).length,
      approved: posts.filter((post) => post.is_approved).length,
    }),
    [posts],
  );

  const filtered = useMemo(() => {
    const needle = query.trim().toLowerCase();
    const result = posts.filter((post) => {
      if (status === 'pending' && post.is_approved) return false;
      if (status === 'approved' && !post.is_approved) return false;
      if (category !== 'all' && post.category !== Number(category)) return false;
      if (!needle) return true;

      const owner = ownerFor(post, users);
      const haystack = [
        post.title,
        post.description,
        categoryFor(post, categories),
        owner ? displayName(owner) : '',
        owner?.username || '',
      ]
        .join(' ')
        .toLowerCase();
      return haystack.includes(needle);
    });

    return result.sort((a, b) => {
      if (sort === 'oldest') return new Date(a.date_posted || 0) - new Date(b.date_posted || 0);
      if (sort === 'price-high') return Number(b.price) - Number(a.price);
      if (sort === 'price-low') return Number(a.price) - Number(b.price);
      return new Date(b.date_posted || 0) - new Date(a.date_posted || 0);
    });
  }, [posts, users, categories, query, status, category, sort]);

  const pageCount = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  useEffect(() => {
    if (page > pageCount) setPage(pageCount);
  }, [page, pageCount]);

  const paged = filtered.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);
  const selected = posts.find((post) => post.id === selectedId) || null;
  const selectedOwner = selected ? ownerFor(selected, users) : null;
  const filtersActive = Boolean(query) || status !== 'all' || category !== 'all' || sort !== 'newest';

  function resetFilters() {
    setQuery('');
    setStatus('all');
    setCategory('all');
    setSort('newest');
  }

  async function toggleApproval(post) {
    setBusyId(post.id);
    await onSetApproval(post);
    setBusyId(null);
  }

  async function confirmDelete() {
    if (!deleteTarget) return;
    setBusyId(deleteTarget.id);
    const deleted = await onDeletePost(deleteTarget);
    setBusyId(null);
    if (deleted) {
      if (selectedId === deleteTarget.id) setSelectedId(null);
      setDeleteTarget(null);
    }
  }

  function exportCsv() {
    const header = ['ID', 'Title', 'Category', 'Seller', 'Price (toman)', 'Status', 'Posted'];
    const rows = filtered.map((post) => {
      const owner = ownerFor(post, users);
      return [
        post.id,
        post.title,
        categoryFor(post, categories),
        owner ? `${displayName(owner)} (@${owner.username})` : `User #${post.owner}`,
        post.price,
        post.is_approved ? 'Approved' : 'Pending',
        post.date_posted || '',
      ];
    });
    const csv = [header, ...rows]
      .map((row) => row.map((cell) => `"${String(cell ?? '').replace(/"/g, '""')}"`).join(','))
      .join('\r\n');
    const blob = new Blob([`\uFEFF${csv}`], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `bazaro-listings-${new Date().toISOString().slice(0, 10)}.csv`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
    notify?.(`Exported ${filtered.length} listing${filtered.length === 1 ? '' : 's'}.`);
  }

  return (
    <div className="page-stack">
      <div className="page-head">
        <div>
          <span className="eyebrow">CATALOG</span>
          <p className="page-sub">
            Review submissions, approve listings, and keep the marketplace tidy.
          </p>
        </div>
        <div className="page-head-actions">
          <button
            type="button"
            className="btn btn-ghost"
            onClick={exportCsv}
            disabled={!filtered.length}
            title="Download the current filtered view as a CSV file"
          >
            <Download size={15} />
            Export CSV
          </button>
        </div>
      </div>

      <div className="toolbar">
        <SearchInput
          value={query}
          onChange={setQuery}
          placeholder="Search listings, sellers, categories…"
        />

        <div className="segmented" role="group" aria-label="Filter by status">
          {[
            { id: 'all', label: 'All', count: counts.all },
            { id: 'pending', label: 'Pending', count: counts.pending },
            { id: 'approved', label: 'Approved', count: counts.approved },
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
          value={category}
          onChange={(event) => setCategory(event.target.value)}
          aria-label="Filter by category"
        >
          <option value="all">All categories</option>
          {categories.map((item) => (
            <option value={item.id} key={item.id}>
              {item.title}
            </option>
          ))}
        </select>

        <select
          className="select"
          value={sort}
          onChange={(event) => setSort(event.target.value)}
          aria-label="Sort listings"
        >
          <option value="newest">Newest first</option>
          <option value="oldest">Oldest first</option>
          <option value="price-high">Price: high to low</option>
          <option value="price-low">Price: low to high</option>
        </select>

        {filtersActive ? (
          <button type="button" className="btn btn-ghost btn-sm" onClick={resetFilters}>
            <X size={14} />
            Clear
          </button>
        ) : null}
      </div>

      <div className="panel table-panel">
        {loading && !posts.length ? (
          <TableSkeleton rows={7} />
        ) : filtered.length === 0 ? (
          <EmptyState
            icon={Package}
            title={filtersActive ? 'No matching listings' : 'No listings yet'}
            description={
              filtersActive
                ? 'Try a different search or clear the filters to see everything.'
                : 'When sellers submit listings, they will appear here for review.'
            }
          >
            {filtersActive ? (
              <button type="button" className="btn btn-ghost btn-sm" onClick={resetFilters}>
                <RotateCcw size={14} />
                Reset filters
              </button>
            ) : null}
          </EmptyState>
        ) : (
          <>
            <div className="table-scroll">
              <table className="table">
                <thead>
                  <tr>
                    <th>Listing</th>
                    <th>Category</th>
                    <th>Seller</th>
                    <th>Price</th>
                    <th className="hide-sm">Posted</th>
                    <th>Status</th>
                    <th className="actions-cell">
                      <span className="sr-only">Actions</span>
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {paged.map((post) => {
                    const owner = ownerFor(post, users);
                    return (
                      <tr className="clickable" key={post.id} onClick={() => setSelectedId(post.id)}>
                        <td>
                          <div className="table-listing">
                            <Thumb src={post.image} alt={post.title} size="sm" />
                            <div>
                              <b>{post.title}</b>
                              <span>{truncate(post.description, 68)}</span>
                            </div>
                          </div>
                        </td>
                        <td>
                          <span className="category-chip">{categoryFor(post, categories)}</span>
                        </td>
                        <td>
                          <div className="seller-cell">
                            {owner ? <span className="seller-name">{displayName(owner)}</span> : null}
                            {!owner ? <span className="seller-name muted-text">User #{post.owner}</span> : null}
                          </div>
                        </td>
                        <td className="price-cell">
                          {formatPrice(post.price)} <small>toman</small>
                        </td>
                        <td className="hide-sm">{formatDate(post.date_posted)}</td>
                        <td>
                          <StatusPill approved={post.is_approved} />
                        </td>
                        <td className="actions-cell" onClick={(event) => event.stopPropagation()}>
                          <button
                            type="button"
                            className={`icon-btn ${post.is_approved ? '' : 'approve'}`}
                            title={post.is_approved ? 'Move back to pending' : 'Approve listing'}
                            onClick={() => toggleApproval(post)}
                            disabled={busyId === post.id}
                          >
                            {post.is_approved ? <EyeOff size={16} /> : <Check size={16} />}
                          </button>
                          <button
                            type="button"
                            className="icon-btn"
                            title="View details"
                            onClick={() => setSelectedId(post.id)}
                          >
                            <Eye size={16} />
                          </button>
                          <button
                            type="button"
                            className="icon-btn danger"
                            title="Delete listing"
                            onClick={() => setDeleteTarget(post)}
                          >
                            <Trash2 size={16} />
                          </button>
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
            {hasMore ? (
              <button
                type="button"
                className="panel-link"
                onClick={onLoadMore}
                disabled={loadingMore}
              >
                {loadingMore
                  ? 'Loading more listings…'
                  : `Load more listings (${Math.max((total || posts.length) - posts.length, 0)} remaining)`}
              </button>
            ) : null}
          </>
        )}
      </div>

      <Drawer
        open={Boolean(selected)}
        onClose={() => setSelectedId(null)}
        title="Listing details"
        footer={
          selected ? (
            <>
              <button type="button" className="btn btn-ghost" onClick={() => setDeleteTarget(selected)}>
                <Trash2 size={15} />
                Delete
              </button>
              <button
                type="button"
                className={`btn ${selected.is_approved ? 'btn-ghost' : 'btn-primary'}`}
                onClick={() => toggleApproval(selected)}
                disabled={busyId === selected.id}
              >
                {selected.is_approved ? <EyeOff size={15} /> : <Check size={15} />}
                {selected.is_approved ? 'Unpublish' : 'Approve listing'}
              </button>
            </>
          ) : null
        }
      >
        {selected ? (
          <>
            <Thumb src={selected.image} alt={selected.title} className="thumb-hero" />
            <div className="drawer-title">
              <div>
                <span className="eyebrow">{categoryFor(selected, categories)}</span>
                <h2>{selected.title}</h2>
              </div>
              <StatusPill approved={selected.is_approved} />
            </div>
            <div className="price-lg">
              {formatPrice(selected.price)} <small>toman</small>
            </div>

            <dl className="detail-list">
              <div>
                <dt>Seller</dt>
                <dd>{selectedOwner ? displayName(selectedOwner) : `User #${selected.owner}`}</dd>
              </div>
              <div>
                <dt>Username</dt>
                <dd>{selectedOwner ? `@${selectedOwner.username}` : '—'}</dd>
              </div>
              <div>
                <dt>Posted</dt>
                <dd>{formatDateTime(selected.date_posted)}</dd>
              </div>
              <div>
                <dt>Listing ID</dt>
                <dd>#{selected.id}</dd>
              </div>
            </dl>

            <div className="drawer-desc">
              <h4>Description</h4>
              <p>{selected.description || 'No description provided.'}</p>
            </div>
          </>
        ) : null}
      </Drawer>

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete this listing?"
        description={
          deleteTarget
            ? `“${deleteTarget.title}” will be permanently removed from Bazaro. This cannot be undone.`
            : ''
        }
        confirmLabel="Delete listing"
        busy={Boolean(deleteTarget && busyId === deleteTarget.id)}
        onCancel={() => setDeleteTarget(null)}
        onConfirm={confirmDelete}
      />
    </div>
  );
}
