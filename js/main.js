document.addEventListener('DOMContentLoaded', () => {
  fetch('./posts.json')
    .then(response => {
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      return response.json();
    })
    .then(data => {
      const container = document.getElementById('blog-posts');
      if (!container) {
        console.error('Container #blog-posts not found');
        return;
      }
      data.forEach(post => {
        const card = document.createElement('div');
        card.className = 'post-card';
        card.innerHTML = `
          <h3>${post.title}</h3>
          <p>${post.summary}</p>
          <small>${new Date(post.date).toDateString()}</small><br>
          <a href="${post.link}" target="_blank">Read More →</a>
        `;
        container.appendChild(card);
      });
    })
    .catch(error => {
      console.error('Error loading blog posts:', error);
    });
});
