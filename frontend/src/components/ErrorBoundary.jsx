import { Component } from "react";

// Catches render-time errors in any child and shows the error message inline
// instead of letting React unmount the whole subtree and leave a blank page.
// Without this, a thrown error during render produces a white screen and
// the user (and developer) has to dig into devtools to find out why.

export default class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { error: null };
  }

  static getDerivedStateFromError(error) {
    return { error };
  }

  componentDidCatch(error, info) {
    // Log so dev sees it without opening React DevTools.
    // eslint-disable-next-line no-console
    console.error("ErrorBoundary caught:", error, info);
  }

  reset = () => this.setState({ error: null });

  render() {
    if (this.state.error) {
      return (
        <div className="ds-u-padding--3 ds-u-border--2 ds-u-radius">
          <h2 className="ds-h3 ds-u-margin-top--0">Something went wrong</h2>
          <pre
            style={{
              whiteSpace: "pre-wrap",
              fontSize: "0.85rem",
              background: "#f9f9f9",
              padding: "12px",
              borderRadius: "4px",
            }}
          >
            {String(this.state.error?.message || this.state.error)}
          </pre>
          <button
            type="button"
            className="ds-c-button"
            onClick={this.reset}
          >
            Try again
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}