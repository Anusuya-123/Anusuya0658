import "./globals.css";

export const metadata = {
  title: "Smart Flashcard Generator",
  description: "Turn your study notes into flashcards automatically using NLP.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
