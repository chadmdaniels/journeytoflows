# Journey to Flows

**Helping SFMC practitioners make the switch from Journey Builder to Flows.**

Welcome to the central hub for mastering Salesforce Marketing Cloud's flow-based orchestration. This project provides guides, breakdowns, and playbooks for scaling customer journeys.

## Features

-   **Dynamic Content**: Blog posts are loaded dynamically from `posts.json`, making it easy to update content without touching the HTML.
-   **Theme Toggling**: Built-in Dark and Light mode support with preference persistence.
-   **Responsive Design**: Optimized for various screen sizes using modern CSS.
-   **SEO Optimized**: Includes meta descriptions and semantic HTML structure.

## Project Structure

-   `index.html`: The main entry point of the website.
-   `style.css`: Contains all the styling for the application.
-   `js/`:
    -   `main.js`: Handles fetching and rendering of blog posts.
    -   `darkmode-toggle.js`: Manages the color theme logic.
-   `posts.json`: A JSON file containing the blog post data (title, summary, date, link).

## Getting Started

To run this project locally:

1.  Clone the repository.
2.  Open `index.html` in your web browser.
    -   *Note*: For the best experience, use a local development server (e.g., Live Server in VS Code) to ensure `fetch` requests work correctly without CORS issues, although the current implementation supports relative paths.

## Customization

### Adding a New Post

1.  Open `posts.json`.
2.  Add a new object to the array:
    ```json
    {
      "title": "Your New Post Title",
      "summary": "A brief summary of the post.",
      "date": "YYYY-MM-DD",
      "link": "path/to/your/post.html"
    }
    ```
3.  Refresh the page to see the new post.

## License

[MIT](LICENSE)
