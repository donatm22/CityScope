import { Link } from 'react-router'

function NotFoundPage() {
  return (
    <>
      <h1>Faqja nuk u gjet</h1>
      <p>
        <Link to="/">Kthehu te skenaret</Link>
      </p>
    </>
  )
}

export default NotFoundPage
