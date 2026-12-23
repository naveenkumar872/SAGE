import AuthForm from '../components/AuthForm';

export default function SignupPage({ onLogin }) {
  return <AuthForm register onLogin={onLogin}/>;
}
