if (window.Office) {
  Office.initialize = () => {
    console.log('Lexbox commands loaded');
  };
} else {
  console.log('Office.js not available');
}
