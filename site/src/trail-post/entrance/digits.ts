// Shared by the build and the search in the browser.
/** «1 400 000» as one number. */
export const joinDigits = (text: string) => text.replace(/(\d)\s(?=\d{3}(?!\d))/g, '$1');
