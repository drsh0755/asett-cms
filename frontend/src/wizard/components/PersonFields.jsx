import { TextField, Dropdown } from "@cmsgov/design-system";
import { useLookups } from "../../hooks/useLookups.js";
import { validateMI } from "./validation.js";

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

export default function PersonFields({
  value,
  onPatch,
  idPrefix = "",
  legend = "Personal Information",
  // Default required: first/last only. Step 5 FAE will pass title_id: true.
  required = { title_id: false, first_name: true, last_name: true },
}) {
  const { data: lookups } = useLookups();
  const titles = lookups?.titles || [];

  const titleOptions = [
    { label: "— Select title —", value: "" },
    ...titles.map((t) => ({ label: t.name, value: String(t.title_id) })),
  ];

  const miError = validateMI(value.middle_initial);

  return (
    <fieldset className="ds-c-fieldset ds-u-margin-bottom--4">
      <legend className="ds-h3 ds-u-margin-bottom--2">{legend}</legend>

      <Dropdown
        name={`${idPrefix}title_id`}
        label={req("Title", required.title_id)}
        value={String(value.title_id || "")}
        onChange={(e) =>
          onPatch({ title_id: e.target.value ? Number(e.target.value) : null })
        }
        options={titleOptions}
      />

      <div className="ds-l-row ds-u-margin-top--3">
        <div className="ds-l-col--12 ds-l-md-col--5">
          <TextField
            name={`${idPrefix}first_name`}
            label={req("First name", required.first_name)}
            value={value.first_name || ""}
            onChange={(e) => onPatch({ first_name: e.target.value })}
            autoComplete="given-name"
          />
        </div>
        <div className="ds-l-col--12 ds-l-md-col--2">
          <TextField
            name={`${idPrefix}middle_initial`}
            label="MI"
            maxLength={1}
            value={value.middle_initial || ""}
            onChange={(e) =>
              onPatch({ middle_initial: e.target.value.toUpperCase() })
            }
            errorMessage={miError || undefined}
            autoComplete="additional-name"
          />
        </div>
        <div className="ds-l-col--12 ds-l-md-col--5">
          <TextField
            name={`${idPrefix}last_name`}
            label={req("Last name", required.last_name)}
            value={value.last_name || ""}
            onChange={(e) => onPatch({ last_name: e.target.value })}
            autoComplete="family-name"
          />
        </div>
      </div>
    </fieldset>
  );
}
