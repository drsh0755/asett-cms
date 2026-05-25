export default function SiteChrome({ children }) {
  return (
    <>
      <a className="ds-c-skip-nav" href="#main-content">
        Skip to main content
      </a>

      <header className="ds-base--inverse ds-u-padding-y--2">
        <div className="ds-l-container">
          <p className="ds-u-margin--0 ds-u-font-size--sm">
            An official website of the U.S. government
          </p>
          <p className="ds-u-margin--0 ds-u-font-weight--bold">
            Centers for Medicare &amp; Medicaid Services
          </p>
        </div>
      </header>

      {children}

      <footer className="ds-base--inverse ds-u-padding-y--3 ds-u-margin-top--6">
        <div className="ds-l-container">
          <p className="ds-u-margin--0 ds-u-font-size--sm">
            ASETT showcase build &mdash; Centers for Medicare &amp; Medicaid
            Services
          </p>
        </div>
      </footer>
    </>
  );
}
