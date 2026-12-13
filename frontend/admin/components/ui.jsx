import { useEffect, useState } from 'react';
import { createPortal } from 'react-dom';
import {
  AlertCircle,
  AlertTriangle,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Image as ImageIcon,
  LoaderCircle,
  Search,
  X,
} from 'lucide-react';
import { mediaUrl } from '../api.js';
import { initials } from '../utils.js';

export function Thumb({ src, alt = '', className = '', size }) {
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    setFailed(false);
  }, [src]);

  const classes = ['thumb', size ? `thumb-${size}` : '', className].filter(Boolean).join(' ');
  const url = mediaUrl(src);

  if (!url || failed) {
    return (
      <div className={`${classes} thumb-fallback`} aria-hidden="true">
        <ImageIcon size={size === 'sm' ? 15 : 19} />
      </div>
    );
  }

  return <img className={classes} src={url} alt={alt} loading="lazy" onError={() => setFailed(true)} />;
}

export function Avatar({ name, size = 'md', className = '' }) {
  return (
    <span className={`avatar avatar-${size} ${className}`.trim()} aria-hidden="true">
      {initials(name)}
    </span>
  );
}

export function StatusPill({ approved }) {
  return (
    <span className={`pill ${approved ? 'approved' : 'pending'}`}>
      {approved ? 'Approved' : 'Pending'}
    </span>
  );
}

export function AccountPill({ active }) {
  return (
    <span className={`pill ${active ? 'account-active' : 'account-inactive'}`}>
      {active ? 'Active' : 'Inactive'}
    </span>
  );
}

export function SearchInput({ value, onChange, placeholder = 'Search…', className = '' }) {
  return (
    <label className={`searchbox ${className}`.trim()}>
      <Search size={16} />
      <input value={value} onChange={(event) => onChange(event.target.value)} placeholder={placeholder} />
    </label>
  );
}

export function Field({ label, hint, children }) {
  return (
    <label className="field">
      <span>{label}</span>
      {children}
      {hint ? <small>{hint}</small> : null}
    </label>
  );
}

function useDialogBehavior(open, onClose) {
  useEffect(() => {
    if (!open) return undefined;
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    const handleKey = (event) => {
      if (event.key === 'Escape') onClose();
    };
    document.addEventListener('keydown', handleKey);
    return () => {
      document.removeEventListener('keydown', handleKey);
      document.body.style.overflow = previousOverflow;
    };
  }, [open, onClose]);
}

export function Modal({ open, onClose, title, subtitle, children, footer, size = 'md', closeLabel = 'Close' }) {
  useDialogBehavior(open, onClose);
  if (!open) return null;

  return createPortal(
    <div
      className="overlay"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <div className={`modal modal-${size}`} role="dialog" aria-modal="true" aria-label={title}>
        <header className="modal-head">
          <div>
            <h3>{title}</h3>
            {subtitle ? <p>{subtitle}</p> : null}
          </div>
          <button type="button" className="icon-btn" onClick={onClose} aria-label={closeLabel}>
            <X size={18} />
          </button>
        </header>
        <div className="modal-body">{children}</div>
        {footer ? <footer className="modal-foot">{footer}</footer> : null}
      </div>
    </div>,
    document.body,
  );
}

export function ConfirmDialog({
  open,
  title,
  description,
  confirmLabel = 'Confirm',
  busy = false,
  onCancel,
  onConfirm,
  tone = 'danger',
}) {
  return (
    <Modal
      open={open}
      onClose={busy ? () => {} : onCancel}
      title={title}
      footer={
        <>
          <button type="button" className="btn btn-ghost" onClick={onCancel} disabled={busy}>
            Cancel
          </button>
          <button
            type="button"
            className={`btn ${tone === 'danger' ? 'btn-danger' : 'btn-primary'}`}
            onClick={onConfirm}
            disabled={busy}
          >
            {busy ? <LoaderCircle size={15} className="spin" /> : null}
            {confirmLabel}
          </button>
        </>
      }
    >
      <div className={`confirm ${tone}`}>
        <span className="confirm-icon">
          <AlertTriangle size={20} />
        </span>
        <p>{description}</p>
      </div>
    </Modal>
  );
}

export function Drawer({ open, onClose, title, children, footer }) {
  useDialogBehavior(open, onClose);
  if (!open) return null;

  return createPortal(
    <div
      className="drawer-overlay"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <aside className="drawer" role="dialog" aria-modal="true" aria-label={title}>
        <header className="drawer-head">
          <h3>{title}</h3>
          <button type="button" className="icon-btn" onClick={onClose} aria-label="Close details">
            <X size={18} />
          </button>
        </header>
        <div className="drawer-body">{children}</div>
        {footer ? <footer className="drawer-foot">{footer}</footer> : null}
      </aside>
    </div>,
    document.body,
  );
}

export function EmptyState({ icon: Icon = ImageIcon, title, description, children }) {
  return (
    <div className="empty">
      <span className="empty-icon">
        <Icon size={21} />
      </span>
      <h4>{title}</h4>
      {description ? <p>{description}</p> : null}
      {children}
    </div>
  );
}

export function Pagination({ page, pageCount, total, pageSize, onChange }) {
  if (!total) return null;
  const from = (page - 1) * pageSize + 1;
  const to = Math.min(page * pageSize, total);

  return (
    <div className="pagination">
      <span>
        Showing {from}–{to} of {total}
      </span>
      <div>
        <button type="button" onClick={() => onChange(page - 1)} disabled={page <= 1} aria-label="Previous page">
          <ChevronLeft size={16} />
        </button>
        <span className="page-indicator">
          {page} / {Math.max(1, pageCount)}
        </span>
        <button
          type="button"
          onClick={() => onChange(page + 1)}
          disabled={page >= pageCount}
          aria-label="Next page"
        >
          <ChevronRight size={16} />
        </button>
      </div>
    </div>
  );
}

export function ErrorBanner({ message, onRetry }) {
  return (
    <div className="error-banner" role="alert">
      <AlertCircle size={17} />
      <span>{message}</span>
      {onRetry ? (
        <button type="button" className="btn btn-ghost btn-sm" onClick={onRetry}>
          Try again
        </button>
      ) : null}
    </div>
  );
}

export function InfoBanner({ icon: Icon = AlertCircle, children }) {
  return (
    <div className="info-banner">
      <Icon size={17} />
      <span>{children}</span>
    </div>
  );
}

export function Toast({ toast }) {
  if (!toast) return null;
  const Icon = toast.tone === 'error' ? AlertCircle : CheckCircle2;
  return (
    <div className={`admin-toast ${toast.tone || 'success'}`} role="status">
      <Icon size={17} />
      <span>{toast.message}</span>
    </div>
  );
}

export function Skeleton({ width = '100%', height = 14, radius = 6, className = '' }) {
  return (
    <span
      className={`skeleton ${className}`.trim()}
      style={{ display: 'block', width, height, borderRadius: radius }}
    />
  );
}

export function TableSkeleton({ rows = 6 }) {
  return (
    <div className="table-skeleton">
      {Array.from({ length: rows }).map((_, index) => (
        <div className="table-skeleton-row" key={index}>
          <Skeleton width={40} height={40} radius={9} />
          <div>
            <Skeleton width="45%" height={12} />
            <Skeleton width="28%" height={10} />
          </div>
          <Skeleton width={80} height={11} />
          <Skeleton width={60} height={11} />
        </div>
      ))}
    </div>
  );
}

export function Spinner({ label = 'Loading…' }) {
  return (
    <div className="inline-loading">
      <LoaderCircle size={18} className="spin" />
      <span>{label}</span>
    </div>
  );
}
