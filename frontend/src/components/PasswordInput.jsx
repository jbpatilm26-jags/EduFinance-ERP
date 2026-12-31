import { useState } from "react";
import { Eye, EyeOff } from "lucide-react";

export default function PasswordInput({
  label = "Password",
  value,
  onChange,
  autoComplete = "current-password",
  minLength,
}) {
  const [visible, setVisible] = useState(false);

  return (
    <label className="block">
      <span className="field-label">{label}</span>

      <div className="relative">
        <input
          className="input-field pr-12"
          type={visible ? "text" : "password"}
          value={value}
          onChange={onChange}
          autoComplete={autoComplete}
          minLength={minLength}
          placeholder="Enter password"
          required
        />

        <button
          type="button"
          aria-label={
            visible ? "Hide password" : "Show password"
          }
          aria-pressed={visible}
          onClick={() => setVisible(!visible)}
          className="absolute right-3 top-1/2
                     -translate-y-1/2 text-slate-500"
        >
          {visible ? (
            <EyeOff size={19} />
          ) : (
            <Eye size={19} />
          )}
        </button>
      </div>
    </label>
  );
}