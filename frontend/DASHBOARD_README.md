# PLUTO Dashboard Design

A premium, desktop-first AI dashboard with an evidence-first, research-grade aesthetic inspired by NotebookLM and ReactBits.

## 🎨 Design System

### Canvas & Layout

- **Fixed desktop canvas**: 1440 × 900
- **Grid system**: 12-column grid with 24px gutters, 32px outer padding
- **Three-column layout**:
  - Left sidebar: ~260px (sources/insights)
  - Center workspace: fluid, dominant (chat/reasoning)
  - Right evidence panel: ~300px (confidence/evidence cards)
- **Fully responsive**: Side panels collapse into drawers on tablet/mobile

### Visual Style

- **Theme**: Dark mode first with light mode equivalent
- **Glassmorphism**: Subtle blur + low opacity backgrounds
- **Depth**: Soft shadows instead of heavy borders
- **Accent color**: Soft purple (#a78bfa)
- **Corners**: Rounded everywhere (10–14px)
- **Transitions**: Smooth hover and focus states

### Typography

- **Font**: Inter (modern sans-serif)
- **Hierarchy**:
  - Headings: medium weight
  - Body: regular
  - Meta text: muted, smaller

### Color System

#### Dark Mode (Primary)
- Background: `#0a0a0f` (near-black/deep navy)
- Surface: `#14141f` (dark glass surfaces)
- Surface Glass: `rgba(20, 20, 31, 0.7)`
- Border: `#1f1f2e` (ultra-low contrast)
- Text: `#e5e7eb`
- Text Muted: `#9ca3af`
- Accent: `#a78bfa` (soft purple)

#### Light Mode (Secondary)
- Background: `#fafafa` (off-white)
- Surface: `#ffffff` (white cards)
- Border: `#e5e7eb`
- Text: `#111827`
- Text Muted: `#6b7280`
- Accent: `#a78bfa` (same purple)

## 🏗️ Components

### Header
- Minimal top header with text logo "PLUTO."
- Right side: outline icons (search, notifications, user avatar)
- No heavy navbar, clean and lightweight

### Left Panel — Sources/Insights
- Collapsible like NotebookLM
- **Features**:
  - "+ Add sources" primary button
  - Drag-and-drop upload zone
  - List of recent documents (file icon, filename, timestamp)
  - Hover elevation effects
  - Bottom CTA: "+ New Notebook"
- **Collapsed state**: Icons only

### Center Panel — Main Workspace
- **Upload/Start Area**:
  - Large dashed upload container
  - Cloud/document icon
  - "Upload files or search the web to begin"
  - Primary button + secondary text link

- **Chat & Reasoning Area**:
  - Threaded layout with user queries and AI responses
  - Source chips below queries
  - AI responses with:
    - Bullet points
    - Clear spacing
    - Inline clickable citations
    - Soft error states (not alarming)

- **Input Bar** (fixed at bottom):
  - Rounded input field
  - Placeholder: "Ask a question grounded in your sources…"
  - Purple paper-plane send icon
  - Subtle focus glow

### Right Panel — Evidence
- Collapsible panel
- **Features**:
  - Circular confidence indicator (e.g., "Strong Evidence: 94%")
  - Evidence cards with:
    - File icon
    - Filename
    - Timestamp
    - Confidence bar
  - Footer: "X sources used"
- **Collapsed state**: Icons only

## 🚀 Usage

### Access the Dashboard
Navigate to `/dashboard` route in your application.

### Key Features
1. **File Upload**: Drag and drop or click to upload documents
2. **Source Management**: View and manage uploaded sources in the left panel
3. **AI Chat**: Ask evidence-based questions in the center panel
4. **Evidence Tracking**: View confidence scores and supporting sources in the right panel
5. **Responsive**: Panels collapse on smaller screens for optimal mobile experience

## 🛠️ Technical Stack

- **React**: Component-based UI
- **Tailwind CSS**: Utility-first styling with custom theme
- **React Router**: Navigation
- **Custom CSS**: Glassmorphism effects and animations

## 🎯 Design Philosophy

- **Trustworthy**: Clear visual hierarchy and evidence-first approach
- **Precise**: Exact spacing, consistent design system
- **Evidence-driven**: All responses backed by source citations
- **Calm and focused**: Suitable for AI research, RAG systems, and professional demos
- **Premium feel**: Subtle animations, glassmorphism, and attention to detail

## 📱 Responsive Breakpoints

- **Desktop**: 1440px (primary canvas)
- **Tablet**: Side panels become drawers
- **Mobile**: Single column, center panel always primary

## 🎨 Customization

All colors and spacing can be customized in `tailwind.config.js`:

```javascript
theme: {
  extend: {
    colors: {
      pluto: {
        purple: '#a78bfa',
        // ... more colors
      },
      // ... more theme colors
    }
  }
}
```

## 📄 Files Structure

```
frontend/src/
├── components/
│   └── Dashboard/
│       ├── Dashboard.jsx       # Main container
│       ├── Header.jsx          # Top navigation
│       ├── LeftPanel.jsx       # Sources panel
│       ├── CenterPanel.jsx     # Chat workspace
│       └── RightPanel.jsx      # Evidence panel
├── pages/
│   └── Dashboard.jsx           # Dashboard page wrapper
└── styles/
    └── Dashboard.css           # Custom styles & animations
```

## 🎬 Demo Features

- Interactive file upload with drag-and-drop
- Simulated AI responses with citations
- Confidence scoring visualization
- Smooth panel collapse/expand
- Keyboard shortcuts and focus management
- Evidence cards with hover effects

---

**Built for**: AI research, RAG systems, hackathon demos, and professional evidence-based applications.
