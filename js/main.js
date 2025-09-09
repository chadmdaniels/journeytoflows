fetch('https://raw.githubusercontent.com/chadmdaniels/journeytoflows/main/posts.json') // or full GitHub raw URL
  .then(response => response.json())
  .then(data => {
    const container = document.getElementById('blog-posts');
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
