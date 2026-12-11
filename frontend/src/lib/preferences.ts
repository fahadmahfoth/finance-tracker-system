interface RuntimePreferences {
  currency: string;
  timezone: string;
  dateFormat: 'YYYY-MM-DD' | 'DD/MM/YYYY' | 'MM/DD/YYYY';
  numberFormat: string;
}

let runtimePreferences: RuntimePreferences = {
  currency: 'USD',
  timezone: 'UTC',
  dateFormat: 'YYYY-MM-DD',
  numberFormat: 'en-US',
};

export function setRuntimePreferences(preferences: Partial<RuntimePreferences>) {
  runtimePreferences = {
    ...runtimePreferences,
    ...preferences,
  };
}

export function getRuntimePreferences(): RuntimePreferences {
  return runtimePreferences;
}
