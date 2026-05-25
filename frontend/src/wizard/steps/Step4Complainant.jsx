import { useEffect, useMemo } from "react";
import { useOutletContext } from "react-router-dom";
import { ChoiceList, Alert } from "@cmsgov/design-system";
import { useWizard } from "../WizardContext.jsx";
import { useLookups } from "../../hooks/useLookups.js";
import OrganizationFields from "../components/OrganizationFields.jsx";
import PersonFields from "../components/PersonFields.jsx";
import AddressFields from "../components/AddressFields.jsx";
import ContactFields from "../components/ContactFields.jsx";
import {
  isBlank,
  validateEmail,
  validatePhone,
  validateZip,
  validateMI,
} from "../components/validation.js";

// Anonymous is purely a disclosure flag. CMS still collects all fields; the
// flag controls whether the FAE sees the complainant's identifying info
// during investigation. (FOIA still applies to the underlying data.)
// `consent_to_share_info` in the submission payload is derived from
// is_anonymous at submit time -- they're always inverses.

export default function Step4Complainant() {
  const { setStepHandle } = useOutletContext();
  const { state, actions } = useWizard();
  const { data: lookups, loading, error } = useLookups();

  const c = state.complainant;
  const anonymous = !!c.is_anonymous;

  // OTHER conditional for org type.
  const orgTypes = lookups?.organization_types || [];
  const orgType = orgTypes.find((t) => t.org_type_id === c.org_type_id);
  const orgIsOther = orgType?.code === "OTHER";

  // --- validation ---
  // Required fields are the same regardless of anonymous flag, because
  // anonymous doesn't mean "skip the data" -- it means "don't share with FAE".
  // Required fields. Backend ComplainantIn allows title_id as optional, but
  // we enforce it client-side for consistency with FAE and sandbox UX.
  // (organization_phone, organization_name, org_type_id, email,
  // contact_phone, first/last name, and the full address are all required
  // both server- and client-side.)
  const canGoNext = useMemo(() => {
    const requiredText = [
      c.org_name,
      c.first_name,
      c.last_name,
      c.email,
      c.contact_phone,
      c.org_phone,
      c.address?.line_1,
      c.address?.city,
      c.address?.zip_code,
    ];
    if (requiredText.some(isBlank)) return false;
    if (!c.title_id) return false;        // client-only requirement
    if (!c.org_type_id) return false;
    if (!c.address?.state_code) return false;
    if (orgIsOther && isBlank(c.org_type_other)) return false;

    // Format checks
    if (validateEmail(c.email)) return false;
    if (validatePhone(c.org_phone)) return false;
    if (validatePhone(c.contact_phone)) return false;
    if (validatePhone(c.cell_phone)) return false;
    if (validateZip(c.address?.zip_code)) return false;
    if (validateMI(c.middle_initial)) return false;

    return true;
  }, [c, orgIsOther]);

  useEffect(() => {
    setStepHandle({ canGoNext, onAttemptNext: null });
  }, [setStepHandle, canGoNext]);

  function handleAnonymousChange(e) {
    actions.patchComplainant({ is_anonymous: e.target.value === "yes" });
  }

  if (loading) {
    return <p className="ds-u-color--muted">Loading&hellip;</p>;
  }
  if (error) {
    return (
      <Alert variation="error">
        <p className="ds-c-alert__text">
          Failed to load form options. Please refresh the page.
        </p>
      </Alert>
    );
  }

  return (
    <div className="ds-l-row">
      <div className="ds-l-col--12 ds-l-md-col--10">
        <p className="ds-u-color--muted ds-u-font-size--sm ds-u-margin-top--0 ds-u-margin-bottom--3">
          Fields marked with a red asterisk{" "}
          <span aria-hidden="true" style={{ color: "#cd2026" }}>
            *
          </span>{" "}
          are required.
        </p>

        <fieldset className="ds-c-fieldset ds-u-margin-bottom--3">
          <legend className="ds-h3 ds-u-margin-bottom--2">
            Do you want to remain anonymous?
          </legend>
          <ChoiceList
            type="radio"
            name="is_anonymous"
            label=""
            choices={[
              { label: "Yes", value: "yes", checked: anonymous },
              { label: "No", value: "no", checked: !anonymous },
            ]}
            onChange={handleAnonymousChange}
          />
          <p className="ds-u-color--muted ds-u-font-size--sm ds-u-margin-top--2">
            If you select <strong>Yes</strong>, CMS will not share your
            information with the Filed Against Entity (FAE) during the
            investigation. However, information provided in this complaint
            is subject to the Freedom of Information Act (FOIA).
          </p>
        </fieldset>

        {anonymous && (
          <Alert variation="warn" className="ds-u-margin-bottom--3">
            <p className="ds-c-alert__text ds-u-margin--0">
              You&rsquo;ve chosen to file anonymously. Your name and
              contact details will not be shared with the FAE.
            </p>
          </Alert>
        )}

        <OrganizationFields
          value={c}
          onPatch={actions.patchComplainant}
          idPrefix="cx_"
          legend="Complainant Organization Information"
          labels={{
            org_name: {
              label: "Complainant Organization",
              hint: "The organization you are filing on behalf of.",
            },
            org_role: { label: "Organization Role" },
          }}
        />
        <PersonFields
          value={c}
          onPatch={actions.patchComplainant}
          idPrefix="cx_"
          legend="Complainant Personal Information"
          required={{ title_id: true, first_name: true, last_name: true }}
        />
        <AddressFields
          value={c.address}
          onPatch={actions.patchComplainantAddress}
          idPrefix="cx_addr_"
          legend="Complainant Address Information"
        />
        <ContactFields
          value={c}
          onPatch={actions.patchComplainant}
          idPrefix="cx_"
          legend="Complainant Contact Information"
          labels={{
            email: { label: "Email Address" },
            contact_phone: {
              label: "Contact Number",
              hint: "Format: (123) 456-7890.",
            },
            cell_phone: { label: "Alternate Contact Number", hint: "" },
          }}
          emailReadOnly
          emailHint="Verified email from sign-in."
        />
      </div>
    </div>
  );
}
