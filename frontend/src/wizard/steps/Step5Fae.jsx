import { useEffect, useMemo } from "react";
import { useOutletContext } from "react-router-dom";
import { Alert } from "@cmsgov/design-system";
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

// Filed Against Entity = the org the complaint is being filed against.
// Same fields as the complainant minus the anonymous toggle. The "Person"
// section here represents a point of contact at the FAE, not the FAE itself.
//
// Required per sandbox: FAE Organization, Organization Type, First Name,
// Last Name, Phone Number, Contact Email Address.

export default function Step5Fae() {
  const { setStepHandle } = useOutletContext();
  const { state, actions } = useWizard();
  const { data: lookups, loading, error } = useLookups();

  const f = state.filed_against_entity;

  const orgTypes = lookups?.organization_types || [];
  const orgType = orgTypes.find((t) => t.org_type_id === f.org_type_id);
  const orgIsOther = orgType?.code === "OTHER";

  // Required fields match backend FiledAgainstEntityIn schema:
  //   fae_organization_name, title_id, first_name, last_name,
  //   contact_email, phone_number, plus full address.
  // org_type_id is optional on backend, but we keep it required client-side
  // (matches sandbox UX). org_role, cell_phone, MI optional.
  const canGoNext = useMemo(() => {
    const requiredText = [
      f.org_name,
      f.first_name,
      f.last_name,
      f.email,
      f.contact_phone,
      f.address?.line_1,
      f.address?.city,
      f.address?.zip_code,
    ];
    if (requiredText.some(isBlank)) return false;
    if (!f.title_id) return false;        // required on FAE side
    if (!f.org_type_id) return false;
    if (!f.address?.state_code) return false;
    if (orgIsOther && isBlank(f.org_type_other)) return false;

    if (validateEmail(f.email)) return false;
    if (validatePhone(f.org_phone)) return false;
    if (validatePhone(f.contact_phone)) return false;
    if (validatePhone(f.cell_phone)) return false;
    if (validateZip(f.address?.zip_code)) return false;
    if (validateMI(f.middle_initial)) return false;

    return true;
  }, [f, orgIsOther]);

  useEffect(() => {
    setStepHandle({ canGoNext, onAttemptNext: null });
  }, [setStepHandle, canGoNext]);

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
        <p>
          Provide information about the entity your complaint is filed
          against, along with a point of contact at that organization if
          known.
        </p>

        <p className="ds-u-color--muted ds-u-font-size--sm ds-u-margin-top--0 ds-u-margin-bottom--3">
          Fields marked with a red asterisk{" "}
          <span aria-hidden="true" style={{ color: "#cd2026" }}>
            *
          </span>{" "}
          are required.
        </p>

        <OrganizationFields
          value={f}
          onPatch={actions.patchFae}
          idPrefix="fae_"
          legend="FAE Organization Information"
          labels={{
            org_name: {
              label: "FAE Organization",
              hint: "The organization this complaint is filed against.",
            },
            org_role: { label: "Organization Role" },
            org_phone: {
              label: "Organization Phone Number",
              hint: "Format: (123) 456-7890.",
            },
          }}
          required={{
            org_name: true,
            org_type: true,
            org_phone: false, // optional on FAE per backend
            org_type_other: true,
          }}
        />

        <PersonFields
          value={f}
          onPatch={actions.patchFae}
          idPrefix="fae_"
          legend="FAE Point of Contact Information"
          required={{ title_id: true, first_name: true, last_name: true }}
        />

        <AddressFields
          value={f.address}
          onPatch={actions.patchFaeAddress}
          idPrefix="fae_addr_"
          legend="FAE Address Information"
        />

        <ContactFields
          value={f}
          onPatch={actions.patchFae}
          idPrefix="fae_"
          legend="FAE Contact Information"
          labels={{
            email: { label: "Contact Email Address" },
            contact_phone: {
              label: "Contact Number",
              hint: "Format: (123) 456-7890.",
            },
            cell_phone: { label: "Alternate Contact Number", hint: "" },
          }}
        />
      </div>
    </div>
  );
}
