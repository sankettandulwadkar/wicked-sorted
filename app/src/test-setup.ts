import '@testing-library/jest-dom/vitest';

// jsdom has no scrolling; screens scroll to the top when they change.
window.scrollTo = () => {};
