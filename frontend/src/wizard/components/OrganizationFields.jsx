import { TextField, Dropdown } from "@cmsgov/design-system";
import { useLookups } from "../../hooks/useLookups.js";
import { validatePhone, formatPhoneInput } from "./validation.js";

const DEFAULTS = {
  legend: "Organization Information",
  org_name: {
    label: "Organization name",
    hint: "The organization filing this complaint.",
  },
  org_type: { label: "Organization type" },
  org_type_other: { label: "Specify organization type" },
  org_role: {
    label: "Your role at this organization",
    hint: "For example: Compliance Officer, Provider, Patient.",
  },
  org_phone: {
    label: "Organization phone",
    hint: "Format: (123) 456-7890.",
  },
};

function pick(override, key) {
  if (override == null) return DEFAULTS[key];
  if (typeof override === "string") return { label: override };
  return { ...DEFAULTS[key], ...override };
}

const req = (label, isReq) =>
  isReq ? (
    <>
      {label}{" "}
      <span aria-hidden="true" style={{ color: "#cd2026" }}>
        *
      </span>
    </>
  ) : (
    label
  );

export default function OrganizationFields({
  value,
  onPatch,
  idPrefix = "",
  legend = DEFAULTS.legend,
  labels = {},
  required = {
    org_name: true,
    org_type: true,
    org_phone: true,
    org_type_other: true, // conditional on OTHER selection
  },
}) {
  const { data: lookups } = useLookups();

  const orgTypes = lookups?.organization_types || [];
  const orgTypeOptions = [
    { label: "— Select organization type —", value: "" },
    ...orgTypes.map((t) => ({ label: t.name, value: String(t.org_type_id) })),
  ];

  const selectedOrgType = orgTypes.find(
    (t) => t.org_type_id === value.org_type_id
  );
  const showOrgTypeOther = selectedOrgType?.code === "OTHER";

  const phoneError = validatePhone(value.org_phone);

  const lbl = {
    org_name: pick(labels.org_name, "org_name"),
    org_type: pick(labels.org_type, "org_type"),
    org_type_other: pick(labels.org_type_other, "org_type_other"),
    org_role: pick(labels.org_role, "org_role"),
    org_phone: pick(labels.org_phone, "org_phone"),
  };

  return (
    <fieldset className="ds-c-fieldset ds-u-margin-bottom--4">
      <legend className="ds-h3 ds-u-margin-bottom--2">{legend}</legend>

      <TextField
        name={`${idPrefix}org_name`}
        label={req(lbl.org_name.label, required.org_name)}
        hint={lbl.org_name.hint}
        value={value.org_name || ""}
        onChange={(e) => onPatch({ org_name: e.target.value })}
      />

      <Dropdown
        name={`${idPrefix}org_type_id`}
        label={req(lbl.org_type.label, required.org_type)}
        hint={lbl.org_type.hint}
        value={String(value.org_type_id || "")}
        onChange={(e) =>
          onPatch({
            org_type_id: e.target.value ? Number(e.target.value) : null,
            ...(orgTypes.find((t) => t.org_type_id === Number(e.target.value))
              ?.code === "OTHER"
              ? {}
              : { org_type_other: "" }),
          })
        }
        options={orgTypeOptions}
        className="ds-u-margin-top--3"
      />

      {showOrgTypeOther && (
        <TextField
          name={`${idPrefix}org_type_other`}
          label={req(lbl.org_type_other.label, required.org_type_other)}
          hint={lbl.org_type_other.hint}
          value={value.org_type_other || ""}
          onChange={(e) => onPatch({ org_type_other: e.target.value })}
          className="ds-u-margin-top--3"
        />
      )}

      <TextField
        name={`${idPrefix}org_role`}
        label={lbl.org_role.label}
        hint={lbl.org_role.hint}
        value={value.org_role || ""}
        onChange={(e) => onPatch({ org_role: e.target.value })}
        className="ds-u-margin-top--3"
      />

      <TextField
        name={`${idPrefix}org_phone`}
        label={req(lbl.org_phone.label, required.org_phone)}
        hint={lbl.org_phone.hint}
        value={value.org_phone || ""}
        onChange={(e) =>
          onPatch({ org_phone: formatPhoneInput(e.target.value) })
        }
        errorMessage={phoneError || undefined}
        className="ds-u-margin-top--3"
        inputMode="tel"
        autoComplete="tel"
      />
    </fieldset>
  );
}
