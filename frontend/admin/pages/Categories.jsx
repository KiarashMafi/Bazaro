import { useEffect, useMemo, useState } from 'react';
import {
  Pencil,
  Plus,
  ShieldCheck,
  Tag,
  Tags,
  Trash2,
  X,
} from 'lucide-react';
import {
  ConfirmDialog,
  EmptyState,
  Field,
  InfoBanner,
  Modal,
  SearchInput,
  Skeleton,
} from '../components/ui.jsx';

export default function Categories({
  categories,
  posts,
  me,
  loading,
  onCreateCategory,
  onUpdateCategory,
  onDeleteCategory,
}) {
  const [query, setQuery] = useState('');
  const [createOpen, setCreateOpen] = useState(false);
  const [editTarget, setEditTarget] = useState(null);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [title, setTitle] = useState('');
  const [formError, setFormError] = useState('');
  const [saving, setSaving] = useState(false);
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    if (createOpen || editTarget) {
      setTitle(editTarget?.title || '');
      setFormError('');
    }
  }, [createOpen, editTarget]);

  const counts = useMemo(() => {
    const map = new Map();
    posts.forEach((post) => map.set(post.category, (map.get(post.category) || 0) + 1));
    return map;
  }, [posts]);

  const rows = useMemo(() => {
    const needle = query.trim().toLowerCase();
    return [...categories]
      .filter((category) => !needle || category.title.toLowerCase().includes(needle))
      .map((category) => ({ ...category, count: counts.get(category.id) || 0 }))
      .sort((a, b) => b.count - a.count || a.title.localeCompare(b.title));
  }, [categories, counts, query]);

  const maxCount = Math.max(1, ...rows.map((row) => row.count));
  const categorized = rows.reduce((total, row) => total + row.count, 0);
  const emptyCategories = categories.filter((category) => !counts.get(category.id)).length;

  function openCreate() {
    setTitle('');
    setFormError('');
    setCreateOpen(true);
  }

  function openEdit(category) {
    setTitle(category.title);
    setFormError('');
    setEditTarget(category);
  }

  async function submitForm(event) {
    event.preventDefault();
    const clean = title.trim();
    if (!clean) {
      setFormError('Give the category a name.');
      return;
    }
    setSaving(true);
    setFormError('');
    const saved = editTarget
      ? await onUpdateCategory(editTarget, clean)
      : await onCreateCategory(clean);
    setSaving(false);
    if (saved) {
      setCreateOpen(false);
      setEditTarget(null);
    }
  }

  async function confirmDelete() {
    if (!deleteTarget) return;
    setDeleting(true);
    const deleted = await onDeleteCategory(deleteTarget);
    setDeleting(false);
    if (deleted) setDeleteTarget(null);
  }

  const formOpen = createOpen || Boolean(editTarget);
  const targetCount = deleteTarget ? counts.get(deleteTarget.id) || 0 : 0;

  return (
    <div className="page-stack">
      <div className="page-head">
        <div>
          <span className="eyebrow">CATALOG STRUCTURE</span>
          <p className="page-sub">Organize listings into categories that are easy to browse.</p>
        </div>
        <div className="page-head-actions">
          {me.is_superuser ? (
            <button type="button" className="btn btn-primary" onClick={openCreate}>
              <Plus size={15} />
              New category
            </button>
          ) : null}
        </div>
      </div>

      {!me.is_superuser ? (
        <InfoBanner icon={ShieldCheck}>
          Only superusers can create, rename, or delete categories. You can still review the taxonomy.
        </InfoBanner>
      ) : null}

      <div className="mini-stats">
        <div>
          <b>{categories.length}</b>
          <span>Categories</span>
        </div>
        <div>
          <b>{categorized}</b>
          <span>Categorized listings</span>
        </div>
        <div>
          <b>{emptyCategories}</b>
          <span>Empty categories</span>
        </div>
      </div>

      <div className="toolbar">
        <SearchInput value={query} onChange={setQuery} placeholder="Search categories…" />
        {query ? (
          <button type="button" className="btn btn-ghost btn-sm" onClick={() => setQuery('')}>
            <X size={14} />
            Clear
          </button>
        ) : null}
      </div>

      {loading && !categories.length ? (
        <div className="category-grid">
          {Array.from({ length: 6 }).map((_, index) => (
            <div className="category-card" key={index}>
              <Skeleton width={36} height={36} radius={10} />
              <Skeleton width="55%" height={15} />
              <Skeleton width="35%" height={11} />
              <Skeleton width="100%" height={7} radius={999} />
            </div>
          ))}
        </div>
      ) : rows.length === 0 ? (
        <div className="panel">
          <EmptyState
            icon={Tags}
            title={query ? 'No matching categories' : 'No categories yet'}
            description={
              query
                ? 'Try a different search term.'
                : 'Categories help sellers file their listings and help buyers browse.'
            }
          >
            {query ? (
              <button type="button" className="btn btn-ghost btn-sm" onClick={() => setQuery('')}>
                Clear search
              </button>
            ) : me.is_superuser ? (
              <button type="button" className="btn btn-primary btn-sm" onClick={openCreate}>
                <Plus size={14} />
                Create the first category
              </button>
            ) : null}
          </EmptyState>
        </div>
      ) : (
        <div className="category-grid">
          {rows.map((category) => (
            <article className="category-card" key={category.id}>
              <div className="category-card-top">
                <span className="category-icon">
                  <Tag size={17} />
                </span>
                {me.is_superuser ? (
                  <div className="category-actions">
                    <button
                      type="button"
                      className="icon-btn"
                      title="Rename category"
                      onClick={() => openEdit(category)}
                    >
                      <Pencil size={15} />
                    </button>
                    <button
                      type="button"
                      className="icon-btn danger"
                      title="Delete category"
                      onClick={() => setDeleteTarget(category)}
                    >
                      <Trash2 size={15} />
                    </button>
                  </div>
                ) : null}
              </div>
              <div>
                <h3>{category.title}</h3>
                <p>
                  {category.count} listing{category.count === 1 ? '' : 's'}
                </p>
              </div>
              <div className="bar-track">
                <span
                  className="bar-fill"
                  style={{ width: `${Math.max(category.count ? 6 : 0, (category.count / maxCount) * 100)}%` }}
                />
              </div>
            </article>
          ))}
        </div>
      )}

      <Modal
        open={formOpen}
        onClose={() => (saving ? null : editTarget ? setEditTarget(null) : setCreateOpen(false))}
        title={editTarget ? 'Rename category' : 'New category'}
        subtitle={
          editTarget
            ? 'The new name will appear everywhere the category is used.'
            : 'Add a category sellers can choose when posting an ad.'
        }
        footer={
          <>
            <button
              type="button"
              className="btn btn-ghost"
              onClick={() => (editTarget ? setEditTarget(null) : setCreateOpen(false))}
              disabled={saving}
            >
              Cancel
            </button>
            <button type="submit" form="category-form" className="btn btn-primary" disabled={saving}>
              {editTarget ? 'Save changes' : 'Create category'}
            </button>
          </>
        }
      >
        <form id="category-form" className="form-stack" onSubmit={submitForm}>
          <Field label="Category name">
            <input
              autoFocus
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              placeholder="e.g. Home & Furniture"
              maxLength={100}
              required
            />
          </Field>
          {formError ? <p className="form-inline-error">{formError}</p> : null}
        </form>
      </Modal>

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete this category?"
        description={
          deleteTarget
            ? `“${deleteTarget.title}” will be removed. ${
                targetCount
                  ? `This will also permanently delete ${targetCount} listing${targetCount === 1 ? '' : 's'} filed under it.`
                  : 'It has no listings right now.'
              }`
            : ''
        }
        confirmLabel="Delete category"
        busy={deleting}
        onCancel={() => setDeleteTarget(null)}
        onConfirm={confirmDelete}
      />
    </div>
  );
}
