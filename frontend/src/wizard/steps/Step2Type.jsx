import { useEffect } from "react";
import { useOutletContext } from "react-router-dom";
import { ChoiceList, Alert, Button } from "@cmsgov/design-system";
import { useLookups } from "../../hooks/useLookups.js";
import { useWizard } from "../WizardContext.jsx";

export default function Step2Type() {
  const { setStepHandle } = useOutletContext();
  const { state, actions } = useWizard();
  const { data: lookups, loading, error, retry } = useLookups();

  const selectedId = state.complaint.complaint_type_id;

  // Gate Next on having a selection.
  useEffect(() => {
    setStepHandle({
      canGoNext: selectedId != null,
      onAttemptNext: null,
    });
  }, [setStepHandle, selectedId]);

  function handleChange(e) {
    const id = Number(e.target.value);
    actions.patchComplaint({ complaint_type_id: id });
  }

  if (loading) {
    return (
      <p className="ds-u-color--muted">Loading complaint types&hellip;</p>
    );
  }

  if (error) {
    return (
      <Alert variation="error">
        <h3 className="ds-c-alert__heading">Couldn&rsquo;t load options</h3>
        <p className="ds-c-alert__text">
          {error.message || "Failed to fetch complaint types."}
        </p>
        <Button variation="solid" onClick={retry} className="ds-u-margin-top--2">
          Try again
        </Button>
      </Alert>
    );
  }

  const choices = (lookups.complaint_types || []).map((ct) => ({
    label: (
      <span>
        <strong>{ct.name}</strong>
        {ct.description && (
          <span className="ds-u-display--block ds-u-color--muted ds-u-font-size--sm ds-u-margin-top--1">
            {ct.description}
          </span>
        )}
      </span>
    ),
    value: String(ct.complaint_type_id),
    checked: selectedId === ct.complaint_type_id,
  }));

  return (
    <div className="ds-l-row">
      <div className="ds-l-col--12 ds-l-md-col--10">
        <p>
          Choose the category that best describes the issue you&rsquo;re
          reporting. You&rsquo;ll add more details in the next step.
        </p>

        <p className="ds-u-color--muted ds-u-font-size--sm ds-u-margin-top--0 ds-u-margin-bottom--3">
          Fields marked with a red asterisk{" "}
          <span aria-hidden="true" style={{ color: "#cd2026" }}>
            *
          </span>{" "}
          are required.
        </p>

        <ChoiceList
          type="radio"
          name="complaint_type_id"
          label={
            <>
              What kind of complaint are you filing?{" "}
              <span aria-hidden="true" style={{ color: "#cd2026" }}>
                *
              </span>
            </>
          }
          choices={choices}
          onChange={handleChange}
        />
      </div>
    </div>
  );
}
