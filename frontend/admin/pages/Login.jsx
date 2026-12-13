import { useState } from 'react';
import {
  AlertCircle,
  ArrowLeft,
  Check,
  Eye,
  EyeOff,
  ListChecks,
  LoaderCircle,
  LockKeyhole,
  ShieldCheck,
  Tags,
  User,
  Users,
} from 'lucide-react';
import { getErrorMessage } from '../api.js';
import { Field } from '../components/ui.jsx';

const FEATURES = [
  { icon: ListChecks, text: 'Review and publish marketplace listings' },
  { icon: Users, text: 'Keep seller records organized' },
  { icon: Tags, text: 'Shape the category catalog' },
];

export default function Login({ onLogin, notice = '' }) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  async function handleSubmit(event) {
    event.preventDefault();
    setBusy(true);
    setError('');
    try {
      await onLogin(username.trim(), password);
    } catch (requestError) {
      setError(
        requestError?.status === 401
          ? 'Incorrect username or password. Please try again.'
          : getErrorMessage(requestError),
      );
      setBusy(false);
    }
  }

  return (
    <div className="login-page">
      <section className="login-art">
        <a className="brandline" href="/">
          <span className="brandmark">B</span>
          <span>
            Bazaro
            <small>Find it. Love it.</small>
          </span>
        </a>

        <div className="login-copy">
          <span className="eyebrow">BAZARO OPERATIONS</span>
          <h1>
            Keep the marketplace
            <br />
            in <em>good hands.</em>
          </h1>
          <p>
            One calm place to review listings, support sellers, and keep the shelves
            tidy. Built for the people behind Bazaro.
          </p>

          <div className="login-features">
            {FEATURES.map(({ icon: Icon, text }) => (
              <div className="login-feature" key={text}>
                <span className="login-feature-icon">
                  <Icon size={15} />
                </span>
                {text}
              </div>
            ))}
          </div>

          <div className="login-preview" aria-hidden="true">
            <div className="preview-head">
              <span className="preview-dot" />
              Admin workspace
            </div>
            <div className="preview-row">
              <span className="preview-check">
                <Check size={12} />
              </span>
              New listing reviewed
              <span className="preview-pill">Approved</span>
            </div>
            <div className="preview-row">
              <span className="preview-check muted">
                <Check size={12} />
              </span>
              Seller record updated
              <span className="preview-pill warm">Saved</span>
            </div>
            <div className="preview-bar">
              <span />
            </div>
          </div>
        </div>

        <div className="login-foot">© 2026 Bazaro · Marketplace operations</div>
      </section>

      <section className="login-form-wrap">
        <div className="login-card">
          <div className="login-mobile-brand">
            <span className="brandmark">B</span>
            <span>
              Bazaro
              <small>Admin console</small>
            </span>
          </div>

          <span className="eyebrow">ADMIN CONSOLE</span>
          <h2>Welcome back.</h2>
          <p className="login-sub">
            Sign in with a staff or superuser account to manage Bazaro.
          </p>

          {notice && !error ? (
            <div className="info-banner login-notice">
              <AlertCircle size={16} />
              <span>{notice}</span>
            </div>
          ) : null}

          <form onSubmit={handleSubmit} noValidate>
            <Field label="Username">
              <div className="input-wrap">
                <User size={16} />
                <input
                  autoFocus
                  autoComplete="username"
                  value={username}
                  onChange={(event) => setUsername(event.target.value)}
                  placeholder="Your admin username"
                  required
                />
              </div>
            </Field>

            <Field label="Password">
              <div className="input-wrap">
                <LockKeyhole size={16} />
                <input
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="current-password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  placeholder="Your password"
                  required
                />
                <button
                  type="button"
                  className="peek"
                  onClick={() => setShowPassword((value) => !value)}
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                >
                  {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>
            </Field>

            {error ? (
              <div className="form-error" role="alert">
                <AlertCircle size={16} />
                <span>{error}</span>
              </div>
            ) : null}

            <button type="submit" className="btn btn-primary login-submit" disabled={busy}>
              {busy ? <LoaderCircle size={16} className="spin" /> : <ShieldCheck size={16} />}
              {busy ? 'Signing in…' : 'Sign in to console'}
            </button>
          </form>

          <p className="login-note">
            Admin access only. <a href="/">Return to the storefront</a>
          </p>

          <a className="login-back" href="/">
            <ArrowLeft size={14} /> Back to Bazaro
          </a>
        </div>
      </section>
    </div>
  );
}
