if (window.Office) {
  Office.initialize = () => {
    console.log('Affidava commands loaded');
  };
} else {
  console.log('Office.js not available');
}
