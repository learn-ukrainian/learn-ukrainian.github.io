import { createRoot } from 'react-dom/client';
import '../../../../../trail-post/frame/trail-post-a1.css';
import '../../../../../trail-post/lesson/art.css';
import '../../../../../trail-post/lesson/lesson.css';
import './page.css';
import { Page } from './Page';

createRoot(document.getElementById('lesson')!).render(<Page />);
