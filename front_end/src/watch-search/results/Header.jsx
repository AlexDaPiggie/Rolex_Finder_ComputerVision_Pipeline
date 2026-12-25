import "./Header.css";
import CopyButton from "./CopyButton";

function Header({ title, copyText }) {
  return (
    <header className="prediction-header">
      <h1 className="prediction-model">{title}</h1>
      {copyText && <CopyButton text={copyText} label={`Copy ${copyText}`} />}
    </header>
  );
}

export default Header;
