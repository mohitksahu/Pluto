import React, { useState } from 'react';
import "../styles/components/Login.css";

export default function Login() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');

  const handleSubmit = (e) => {
    e.preventDefault();
    console.log('Login attempt:', { email, password });
    // TODO: Implement actual login logic
  };

  const handleGoogleLogin = () => {
    console.log('Google login clicked');
    // TODO: Implement Google OAuth
  };

  const handleGithubLogin = () => {
    console.log('GitHub login clicked');
    // TODO: Implement GitHub OAuth
  };

  return (
    <div className="login-page">
      <div className="login-card">
        {/* Header */}
        <div className="login-header">
          <h1>
            PLUTO<span>.</span>
          </h1>
          <p className="login-tagline">Truth needs evidence</p>
        </div>

        {/* Email Login */}
        <form className="login-form" onSubmit={handleSubmit}>
          <label>Email</label>
          <input
            type="email"
            placeholder="you@example.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />

          <label>Password</label>
          <input
            type="password"
            placeholder="••••••••"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />

          <button type="submit" className="login-btn">
            Sign in
          </button>
        </form>

        {/* Sign Up Button */}
        <button type="button" className="signup-btn" onClick={() => console.log('Sign up clicked')}>
          Create Account
        </button>

        {/* Divider */}
        <div className="divider">
          <span>or continue with</span>
        </div>

        {/* OAuth Buttons */}
        <div className="oauth-section">
          <button className="oauth-btn google" type="button" onClick={handleGoogleLogin}>
            Continue with Google
          </button>

          <button className="oauth-btn github" type="button" onClick={handleGithubLogin}>
            Continue with GitHub
          </button>
        </div>

        {/* Footer */}
        <div className="login-footer">
          <p>
            Don't have an account? <span>Create one</span>
          </p>
        </div>
      </div>
    </div>
  );
}
